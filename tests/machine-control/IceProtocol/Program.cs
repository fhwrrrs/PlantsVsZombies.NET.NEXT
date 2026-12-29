using System;
using System.Collections.Generic;
using Lawn;
using Lawn.MachineControl;

var normal=new SeedPacket{mPacketType=SeedType.Iceshroom};
var mim=new SeedPacket{mPacketType=SeedType.Imitater,mImitaterType=SeedType.Iceshroom};
var coffee=new SeedPacket{mPacketType=SeedType.InstantCoffee};
var b=new Board{mSeedBank=new SeedBank{mSeedPackets=new[]{normal,mim,coffee},mNumPackets=3}};
var app=new LawnApp{mBoard=b};
var ice=new IceControl();
var acts=new List<WaveControl.Card>();
int checks=0;
void Eq<T>(T a,T e,string name)
{
    checks++;
    if(!EqualityComparer<T>.Default.Equals(a,e))throw new Exception($"{name}: {a} != {e}");
}
string Plant(WaveControl.Card c)
{
    acts.Add(c);
    return "planted"; // The fake does not model actual planting: separate live pool QA is mandatory.
}
var cells=new[]{(1,1),(2,1),(6,1)};
Eq(ice.Start(app,cells),"ice-started","start");
Eq(ice.Start(app,new[]{(1,1),(1,1)}),"invalid-ice-storage","duplicate");
Eq(ice.Start(app,new[]{(7,1)}),"invalid-ice-storage","out of grid");
Eq(ice.Step(app,Plant),"planted","first vacancy");
Eq(acts[^1],new WaveControl.Card(14,1,1),"normal and first slot priority");
Eq(ice.Step(app,Plant),"ice-fill-checked","once per tick");
b.At[0,0].mNormalPlant=new(){mSeedType=SeedType.Iceshroom};
normal.Ready=false;
b.mMainCounter++;
Eq(ice.Step(app,Plant),"planted","imitater fill");
Eq(acts[^1],new WaveControl.Card(62,2,1),"next cell");
b.At[0,1].mNormalPlant=new(){mSeedType=SeedType.Imitater};
b.Illegal[0,5]=true;
b.mMainCounter++;
int before=acts.Count;
Eq(ice.Step(app,Plant),"ice-storage-no-free-cell","morphing occupied + illegal land");
Eq(acts.Count,before,"no illegal click");
b.At[0,5].mNormalPlant=new(){mSeedType=SeedType.Fumeshroom};
Eq(ice.Coffee(app,Plant),"planted","reverse scan skips unrelated mushroom and morphing");
Eq(acts[^1],new WaveControl.Card(35,1,1),"safe coffee");
b.At[0,0].mFlyingPlant=new(){mSeedType=SeedType.InstantCoffee};
Eq(ice.Coffee(app,Plant),"ice-not-asleep","pending coffee lockout");
b.At[0,1].mNormalPlant=new(){mSeedType=SeedType.Iceshroom};
b.At[0,5].mNormalPlant=new(){mSeedType=SeedType.Iceshroom,mWakeUpCounter=50};
Eq(ice.Coffee(app,Plant),"planted","skip waking ice");
Eq(acts[^1],new WaveControl.Card(35,2,1),"reverse ready ice");
b.At[0,1].mNormalPlant.mWakeUpCounter=1;
Eq(ice.Coffee(app,Plant),"ice-not-asleep","all pending awaken");
b.At[0,1].mNormalPlant.mWakeUpCounter=0;
b.At[0,1].mNormalPlant.mOnBungeeState=PlantOnBungeeState.GettingGrabbedByBungee;
Eq(ice.Coffee(app,Plant),"ice-not-asleep","bungee excluded");
coffee.Ready=false;
Eq(ice.Coffee(app,Plant),"coffee-not-ready","natural cooldown");
coffee.Ready=true;
Eq(ice.ResetSeedOrder(new[]{62,14}),"ice-seed-order-set","custom priority");
Eq(ice.ResetSeedOrder(new[]{35}),"invalid-ice-seed-order","only ice seeds");
normal.Ready=true;b.At[0,0]=default;b.mMainCounter++;
Eq(ice.Step(app,Plant),"planted","replenish after empty");
Eq(acts[^1],new WaveControl.Card(62,1,1),"imitator explicit priority");
Eq(ice.Pause(),"ice-paused","stop fill");
Eq(ice.Step(app,Plant),"ice-paused","no fill paused");
Eq(ice.Coffee(app,Plant),"ice-paused","no coffee paused");
Eq(ice.Resume(),"ice-resumed","resume");
b.mCursorObject.mCursorType=CursorType.Plant;
Eq(ice.Step(app,Plant),"cursor-busy","preserve player cursor");
b.mCursorObject.mCursorType=CursorType.Normal;
b.Night=true;
Eq(ice.Step(app,Plant),"ice-storage-unavailable","no nighttime waste");
Eq(ice.Start(app,cells),"ice-storage-unavailable","reject start at night");
b.Night=false;b.Conveyor=true;
Eq(ice.Start(app,cells),"ice-storage-unavailable","conveyor excluded");
b.Conveyor=false;
b.mPaused=true;Eq(ice.Coffee(app,Plant),"ice-storage-unavailable","game pause");
b.mPaused=false;
app.mEasyPlantingCheat=true;Eq(ice.Step(app,Plant),"ice-storage-unavailable","cheat mode excluded");
app.mEasyPlantingCheat=false;
app.mBoard=new Board();
Eq(ice.Step(app,Plant),"ice-board-changed","board identity cancellation");
Eq(ice.Started,false,"clear on change");
Eq(ice.Coffee(app,Plant),"ice-not-started","no stale coffee");
Console.WriteLine($"PASS ice policy {checks} assertions; actual game tested separately.");
