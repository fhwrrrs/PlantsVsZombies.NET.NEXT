using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Collections.Generic;
using Lawn;
using Sexy;
using Microsoft.Xna.Framework;

class LiveBattleQa:PoolSmoke
{
    static string work;
    int seq;
    string which;
    int row,col;
    Board b;
    List<(Coin c,int x,int y)> pinned=new();
    protected override void BeforeQaNewGame(LawnApp a){a.SetMusicVolume(.01);a.SetSfxVolume(.01);}
    static void Main(string[] args)
    {
        work=Path.GetFullPath(args.Single(a=>a.StartsWith("-storage=")).Substring(9));
        if(Directory.Exists(work))throw new Exception("QA requires fresh directory");
        Directory.CreateDirectory(work);
        using var g=new LiveBattleQa();
        g.mGameConfig=new LawnGameConfig {mIronpythonEnabled=false,mStoragePath=Path.Combine(work,"disposable")};
        var t=typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.LiveBridge",true);
        if(!(bool)t.GetMethod("Start",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,null))throw new Exception("no stdio");
        g.Run();
    }
    static bool active(Coin c)=>!c.mIsBeingCollected&&!c.mDead;
    void Pin(Coin c,int x,int y){
        // Native hit region for wrapped/present-with-advice can start 60px above the sprite.
        int off=c.mType is CoinType.PresentPlant or CoinType.AwardPresent || c.IsPresentWithAdvice()?-60:0;
        c.mPosX=x-c.mWidth/2;c.mPosY=y-c.mHeight/2-off;c.mGroundY=(int)c.mPosY;
        c.mHitGround=true;c.mVelX=0;c.mVelY=0;c.mDisappearCounter=0;
    }
    void Drop(CoinType type,int x,int y){
        var c=b.AddCoin(x,y,type,CoinMotion.Coin);Pin(c,x,y);pinned.Add((c,x,y));
    }
    protected override void Update(GameTime t){
        base.Update(t);var app=GlobalStaticVars.gLawnApp;if(app?.mGameScene!=GameScenes.Playing||app.mBoard==null)return;b=app.mBoard;
        foreach(var p in pinned)if(active(p.c))Pin(p.c,p.x,p.y);
        var path=Path.Combine(work,"setup"+seq);if(!File.Exists(path))return;
        var a=File.ReadAllText(path).Split(' ');if(a.Length<4)return;
        var last=pinned.ToArray();foreach(var c in pinned)if(!c.c.mDead)c.c.Die();pinned.Clear();
        which=a[0];row=int.Parse(a[1]);col=int.Parse(a[2]);var type=(CoinType)int.Parse(a[3]);
        if(which=="quit"){Exit();return;}
        int x=b.GridToPixelX(col-1,row-1),y=b.GridToPixelY(col-1,row-1);
        if(which=="plant"){
            foreach(var p in b.mPlants.Where(p=>!p.mDead&&p.mRow==row-1&&p.mPlantCol==col-1))p.Die();
            foreach(var s in b.mSeedBank.mSeedPackets.Where(s=>s!=null)){s.mRefreshing=false;s.mActive=true;s.mRefreshCounter=0;}
        }else if(which=="shovel"||which=="layer"){
            foreach(var p in b.mPlants.Where(p=>!p.mDead&&p.mRow==row-1&&p.mPlantCol==col-1))p.Die();
            if(which=="layer")b.AddPlant(col-1,row-1,SeedType.Lilypad,SeedType.None);
            b.AddPlant(col-1,row-1,SeedType.Peashooter,SeedType.None);
            if(which=="layer")b.AddPlant(col-1,row-1,SeedType.Pumpkinshell,SeedType.None);
        }else if(which is "fire" or "special" or "target-special"){
            var c=b.mPlants.First(p=>!p.mDead&&p.mRow==row-1&&p.mPlantCol==col-1&&p.mSeedType==SeedType.Cobcannon);
            c.mState=PlantState.CobcannonReady;
        }
        if(which is "fire" or "special"){
            foreach(var (dx,dy) in new[]{(40,40),(120,40),(25,20),(55,20),(105,20),(135,20)})Drop(type,x+dx,y+dy);
            if(which=="special")Drop(CoinType.UsableSeedPacket,x+40,y+40);
            int tx=Constants.LAWN_XMIN-40+(int)Math.Round(80*8.42,MidpointRounding.AwayFromZero);
            int ty=b.GridToPixelY(b.PixelToGridXKeepOnBoard(tx-47,0),1)+40;
            if(type!=CoinType.UsableSeedPacket)Drop(type,tx,ty); // same ordinary drops also cover the native target
        }else if(which=="target-special"){
            int tx=Constants.LAWN_XMIN-40+(int)Math.Round(80*8.42,MidpointRounding.AwayFromZero);
            int ty=b.GridToPixelY(b.PixelToGridXKeepOnBoard(tx-47,0),1)+40;
            Drop(type,tx,ty);
        }else if(type!=CoinType.None)Drop(type,x+40,y+40);
        if(which=="end-award")b.mLevelAwardSpawned=true; // disposable terminal fixture only
        int probes=0;
        foreach(var p in pinned)
            if(p.c.MouseHitTest((int)(p.x*Constants.S),(int)(p.y*Constants.S),out _))probes++;
        File.WriteAllText(Path.Combine(work,"ack"+seq),$"{b.mMainCounter} {probes}/{pinned.Count} {string.Join(",",pinned.Select(p=>(int)typeof(GameObject).GetProperty("ControlId",BindingFlags.Instance|BindingFlags.NonPublic|BindingFlags.Public).GetValue(p.c)))} priorcollected={last.Count(p=>p.c.mIsBeingCollected)}");
        seq++;
    }
}
