using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Collections.Generic;
using Lawn;
using Sexy;
using Microsoft.Xna.Framework;
// Test setup adds actual native Coin objects. All collection uses unmodified
// game controls; neither the QA entry nor the worker calls Coin.Collect.
class OrdinaryDrops:AdventureClear{
 static void Main(string[] args){
    if(args.Length!=1||Directory.Exists(args[0]))throw new ArgumentException("fresh disposable path required");
    using var g=new OrdinaryDrops();store=args[0];g.mGameConfig=new LawnGameConfig{mIronpythonEnabled=false,mStoragePath=Path.GetFullPath(store)};
    var t=typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.GameBridge",true);
    if(!(bool)t.GetMethod("StartV2",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,null))throw new Exception("no stdio");
    g.Run();
 }
 static string store;bool added;Coin special,hidden;List<Coin> ordinary=new();
 protected override void Update(GameTime time){
    base.Update(time);var app=GlobalStaticVars.gLawnApp;var b=app?.mBoard;
    if(b==null||app.mGameScene!=GameScenes.Playing||b.mMainCounter<120)return;
    if(!added){
        added=true;var types=new[]{CoinType.Silver,CoinType.Gold,CoinType.Diamond,CoinType.Sun,CoinType.Smallsun,CoinType.Largesun,CoinType.PresentPlant,CoinType.Chocolate,CoinType.UsableSeedPacket,CoinType.Gold};
        for(int i=0;i<types.Length;i++){
            int x=120+110*(i%5),y=155+145*(i/5);
            var c=b.AddCoin(x,y,types[i],CoinMotion.Coin);
            c.mPosX=x;c.mPosY=y;c.mGroundY=y;c.mVelX=c.mVelY=0;c.mHitGround=true;
            if(i==8)special=c;else if(i==9){hidden=c;c.mVisible=false;}else ordinary.Add(c);
        }
    }
    if(special.mIsBeingCollected||hidden.mIsBeingCollected)throw new Exception("nonordinary/hidden drop collected");
    if(ordinary.All(c=>c.mIsBeingCollected||c.mDead)){
        Directory.CreateDirectory(store);File.WriteAllText(Path.Combine(store,"fixture-proof"),"reward and hidden untouched");
    }
 }
}
