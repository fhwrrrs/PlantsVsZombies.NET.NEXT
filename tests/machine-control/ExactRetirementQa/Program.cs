using System;
using System.IO;
using System.Reflection;
using Lawn;
using Sexy;
using Microsoft.Xna.Framework;

// First-party ordinary pool fixture; never compiled into the game.
// No simulation edits after the existing PoolSmoke scenario setup.
class RetirementQa : PoolSmoke
{
    int last=-1,end;
    StreamWriter state;
    protected override void BeforeQaNewGame(LawnApp a){a.SetMusicVolume(.01);a.SetSfxVolume(.01);}
    static void Main(string[] a)
    {
        if(a.Length!=2||a[1] is not ("--isolated-pool-fixture" or "--isolated-private-pool-fixture")||!Path.IsPathFullyQualified(a[0])||Directory.Exists(a[0]))
            throw new ArgumentException("fresh isolated fixture required");
        int n=int.Parse(Environment.GetEnvironmentVariable("PVZ_QA_TICKS")??"600");
        if(n is <50 or >10000)throw new ArgumentOutOfRangeException();
        using var g=new RetirementQa{end=n};
        g.mGameConfig=new LawnGameConfig{mIronpythonEnabled=false,mStoragePath=a[0],mLocale=Constants.LanguageIndex.en};
        var t=typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.GameBridge",true);
        bool privateFixture=a[1]=="--isolated-private-pool-fixture";
        var start=t.GetMethod(privateFixture?"StartPrivateAvzV2":"StartV2",BindingFlags.Static|BindingFlags.NonPublic);
        if(start==null||!(bool)start.Invoke(null,privateFixture?new object[]{a[0]}:null))
            throw new Exception("parent pipes and dedicated private build if requested required");
        using var s=new StreamWriter(new FileStream(Path.Combine(Path.GetDirectoryName(a[0]),"native-state.tsv"),FileMode.CreateNew));
        g.state=s;s.WriteLine("tick\twidget_updates\tapp_counter\tboard_last_widget");
        g.Run();
    }
    protected override void Update(GameTime t)
    {
        base.Update(t);
        if(ExactServiceOnly)return;
        var a=GlobalStaticVars.gLawnApp;var b=a?.mBoard;
        if(a?.mGameScene!=GameScenes.Playing||b==null||b.mMainCounter<=0)return;
        int tick=b.mMainCounter;
        if(tick>end){if(tick>=end+150)Exit();return;}
        if(last==tick)return;
        if(last>=0&&tick!=last+1)throw new Exception($"native gap {last}->{tick}");
        last=tick;state.WriteLine($"{tick}\t{a.mWidgetManager.mUpdateCnt}\t{a.mAppCounter}\t{b.mLastWMUpdateCount}");
    }
}
