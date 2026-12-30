using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Globalization;
using Lawn;
using Sexy;
using Microsoft.Xna.Framework;

// First-party QA only. New isolated storage; no hooks or setters are exposed
// to the strategy. The signed desktop strategy is never loaded by this test.
class CoopQa : PoolSmoke
{
    const BindingFlags Priv=BindingFlags.Static|BindingFlags.NonPublic;
    static readonly MethodInfo rngBegin=typeof(RandomNumbers).GetMethod("QaBegin",Priv);
    static readonly MethodInfo rngCap=typeof(RandomNumbers).GetMethod("QaCapture",Priv);
    static readonly MethodInfo newBuf=typeof(Sexy.Buffer).GetMethod("CreateBoardWriter",Priv);
    static readonly MethodInfo getBuf=typeof(Sexy.Buffer).GetMethod("GetWrittenBytes",BindingFlags.Instance|BindingFlags.NonPublic);
    byte[] commonInitial;
    string traceRoot; int endTick,drawMod,last=-1,seed;StreamWriter state;
    int noDrawCount; bool ready; string lastRng=""; object previousTail;
    protected override void BeforeQaNewGame(LawnApp app){
        app.SetMusicVolume(.01);app.SetSfxVolume(.01);
        rngBegin.Invoke(null,new object[]{seed,false});
    }
    protected override void AfterQaNewGame(LawnApp app){
        // Purely administrative constructor wall-clock ID; normalize both
        // independent fixtures before entering the chooser, never mid-battle.
        app.mBoard.mGameID=12345;
    }
    static string Sha(byte[] x)=>Convert.ToHexString(SHA256.HashData(x));
    string Rng(){
        var snap=rngCap.Invoke(null,null);
        object Get(object x,string k)=>x.GetType().GetProperty(k).GetValue(x);
        object tail=Get(snap,"Tail");
        var added=new Stack<string>();bool continued=false;
        for(object p=tail;p!=null;p=Get(p,"Previous")){
            if(ReferenceEquals(p,previousTail)){continued=true;break;}
            added.Push($"{Get(p,"Method")}:{Get(p,"Argument")}:{Get(p,"Result")}");
        }
        if(!continued)lastRng="";
        if(added.Count>0)lastRng=Sha(Encoding.ASCII.GetBytes(lastRng+"|"+string.Join(";",added)));
        previousTail=tail;
        return $"{Get(snap,"Seed")}:{Get(snap,"Reseeds")}:{Get(snap,"Calls")}:{lastRng}";
    }
    static void Main(string[] args){
        if(args.Length!=2||args[1]!="--isolated-pool-fixture"||Directory.Exists(args[0])||!Path.IsPathFullyQualified(args[0]))throw new ArgumentException("fresh disposable pool profile required");
        if(rngCap==null||rngBegin==null)throw new Exception("QA-only replay RNG build required");
        using var g=new CoopQa{traceRoot=Path.GetDirectoryName(args[0]),
            endTick=int.Parse(Environment.GetEnvironmentVariable("PVZ_QA_TICKS")??"260"),
            drawMod=int.Parse(Environment.GetEnvironmentVariable("PVZ_QA_DRAW_MOD")??"1"),
            seed=int.Parse(Environment.GetEnvironmentVariable("PVZ_QA_SEED")??"20261229")};
        string input=Environment.GetEnvironmentVariable("PVZ_QA_COMMON_INITIAL");
        if(!string.IsNullOrEmpty(input)){
            var info=new FileInfo(input);
            if(info.Length<16||info.Length>2*1024*1024)throw new Exception("invalid first-party fixture size");
            g.commonInitial=File.ReadAllBytes(input);
            if(!string.Equals(Sha(g.commonInitial),Environment.GetEnvironmentVariable("PVZ_QA_COMMON_SHA"),StringComparison.OrdinalIgnoreCase))
                throw new Exception("unverified first-party initial snapshot");
        }
        g.state=new StreamWriter(new FileStream(Path.Combine(g.traceRoot,"native-state.tsv"),FileMode.CreateNew));
        g.state.WriteLine("tick\tboard_save_sha\trng_journal\twidget_updates\tapp_counter\tboard_last_widget\tsemantic");
        g.mGameConfig=new LawnGameConfig{mIronpythonEnabled=false,mStoragePath=args[0]};
        var type=typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.GameBridge",true);
        if(!(bool)type.GetMethod("StartPrivateAvzV2",Priv).Invoke(null,new object[]{args[0]}))throw new Exception("fresh isolated profile and parent pipes required");
        try{g.Run();}finally{g.state.Dispose();}
    }
    protected override bool BeginDraw(){
        var b=GlobalStaticVars.gLawnApp?.mBoard;
        if(ready&&b!=null&&drawMod!=1&&(drawMod==0||(++noDrawCount%drawMod)!=0))return false;
        return base.BeginDraw();
    }
    protected override void Update(GameTime t){
        base.Update(t);
        if(ExactServiceOnly)return;
        var a=GlobalStaticVars.gLawnApp;Board b=a?.mBoard;
        if(a?.mGameScene!=GameScenes.Playing||b==null||b.mMainCounter<=0)return;
        if(last<0&&commonInitial!=null){
            if(b.mMainCounter!=1)throw new Exception("expected first settled native board");
            // Same exact save bytes in each run, on a fresh board, using the
            // existing native loader, independent of chooser wall-clock speed.
            RandomNumbers.Seed(seed);
            typeof(LawnApp).GetMethod("MakeNewBoard",BindingFlags.Instance|BindingFlags.NonPublic,null,new[]{typeof(bool)},null).Invoke(a,new object[]{true});
            b=a.mBoard;
            object[] args={commonInitial,null};
            var load=typeof(Board).GetMethod("TryLoadBoardBytes",BindingFlags.Instance|BindingFlags.NonPublic);
            if(!(bool)load.Invoke(b,args)||b.mMainCounter!=1)throw new InvalidDataException("shared QA checkpoint: "+args[1]);
            a.mBoardResult=BoardResult.None;a.mWidgetManager.mUpdateCnt=b.mLastWMUpdateCount;
            a.mWidgetManager.mLastWMUpdateCount=b.mLastWMUpdateCount;a.mAppCounter=b.mLastWMUpdateCount;
            RandomNumbers.Seed(seed);previousTail=null;lastRng="";
        }
        int tick=b.mMainCounter;
        if(tick>endTick){if(tick>=endTick+150)Exit();return;}
        if(last==tick)return;
        if(last>=0&&tick!=last+1)throw new InvalidDataException($"commit gap {last}->{tick}");
        ready=true;last=tick;
        var writer=(Sexy.Buffer)newBuf.Invoke(null,null);
        if(!b.SaveToFile(writer))throw new InvalidOperationException("native save rejected");
        byte[] bytes=(byte[])getBuf.Invoke(writer,null);
        if(tick<=3||tick==endTick)File.WriteAllBytes(Path.Combine(traceRoot,"board-"+tick+".bin"),bytes);
        string semantic=string.Join("/",b.mCurrentWave,b.mZombieCountDown,b.mSunMoney,b.mSunCountDown,
             string.Join(",",b.mPlants.Select(p=>$"{(int)p.mSeedType}:{p.mRow}:{p.mPlantCol}:{p.mPlantHealth}:{p.mStateCountdown}")),
             string.Join(",",b.mZombies.Select(z=>FormattableString.Invariant($"{(int)z.mZombieType}:{z.mRow}:{z.mPosX:R}:{z.mBodyHealth}:{z.mZombiePhase}"))),
             string.Join(",",b.mSeedBank.mSeedPackets.Take(b.mSeedBank.mNumPackets).Select(s=>$"{(int)s.mPacketType}:{s.mRefreshCounter}:{s.mTimesUsed}")));
        state.WriteLine($"{tick}\t{Sha(bytes)}\t{Rng()}\t{a.mWidgetManager.mUpdateCnt}\t{a.mAppCounter}\t{b.mLastWMUpdateCount}\t{Sha(Encoding.UTF8.GetBytes(semantic))}");

    }
}
