using System;
using System.Linq;
using System.Text.Json;
using Lawn;
using Lawn.MachineControl;

VisibleFrame cache=new();
LawnApp app=new();
Board b=app.mBoard;
int checks=0;
void Assert(bool ok,string why) {checks++;if(!ok)throw new Exception(why);}
JsonElement Read(long e,int t,long? be=null,int? bt=null)=>JsonSerializer.SerializeToElement(cache.Read(app,e,t,1,10,be,bt));
string Kind(JsonElement j)=>j.GetProperty("kind").GetString();
bool B(JsonElement j,string n)=>j.GetProperty(n).GetBoolean();
int N(JsonElement j,string n)=>j.GetProperty(n).GetInt32();
JsonElement Arr(JsonElement j,string n)=>j.GetProperty(n);
int[] IDs(JsonElement j,string n)=>Arr(j,n).EnumerateArray().Select(x=>N(x,"id")).ToArray();

b.mSunMoney=800;
b.mSeedBank.mNumPackets=3;
b.mSeedBank.mSeedPackets[0]=new SeedPacket{mPacketType=SeedType.Peashooter};
b.mSeedBank.mSeedPackets[1]=new SeedPacket{mPacketType=SeedType.Imitater,mImitaterType=SeedType.Iceshroom,Ready=false,mActive=false,mRefreshing=true,mRefreshTime=5000,mRefreshCounter=7};
b.mSeedBank.mSeedPackets[2]=new SeedPacket{mPacketType=SeedType.None};
Plant a=new(){ControlId=5,mRow=0,mPlantCol=1}, p=new(){ControlId=2,mRow=5,mPlantCol=8,mSeedType=SeedType.Iceshroom,mIsAsleep=true};
b.mPlants.AddRange(new[]{a,p,new Plant{ControlId=10,mDead=true},new Plant{ControlId=11,mVisible=false},new Plant{ControlId=12,mSquished=true},
        new Plant{ControlId=13,mOnBungeeState=PlantOnBungeeState.RisingWithBungee}});
Zombie z=new(){ControlId=91,mPosX=100,mRow=5};
b.mZombies.AddRange(new[]{z,new Zombie{ControlId=92,mPosX=800},new Zombie{ControlId=93,mPosX=-1},
    new Zombie{ControlId=94,mDead=true},new Zombie{ControlId=95,mZombiePhase=ZombiePhase.ZombieDying},
    new Zombie{ControlId=96,mVisible=false},new Zombie{ControlId=97,mPosX=float.NaN},
    new Zombie{ControlId=98,mZombiePhase=ZombiePhase.DiggerTunneling},
    new Zombie{ControlId=99,mZombiePhase=ZombiePhase.SnorkelWalkingInPool},
    new Zombie{ControlId=100,mZombieType=ZombieType.Bungee},
    new Zombie{ControlId=101,mZombieHeight=ZombieHeight.DraggedUnder},
    new Zombie{ControlId=102,OnBoard=false},new Zombie{ControlId=103,mPosY=800},
    new Zombie{ControlId=104,mZombieType=ZombieType.Boss},new Zombie{ControlId=105,mRow=6}});
var f=Read(1,10);
Assert(Kind(f)=="full"&&B(f,"complete")&&!B(f,"reset"),"first full");
Assert(N(f,"scene")==2&&N(f,"sun")==800&&N(f,"rows")==6,"pool metadata");
Assert(IDs(f,"plants").SequenceEqual(new[]{2,5}),"plant eligibility and id sort");
Assert(IDs(f,"zombies").SequenceEqual(new[]{91}),"zombie concealment");
Assert(N(Arr(f,"plants")[0],"row")==6&&N(Arr(f,"plants")[0],"col")==9&&B(Arr(f,"plants")[0],"asleep"),"1-based plant location");
Assert(N(Arr(f,"zombies")[0],"row")==6&&N(Arr(f,"zombies")[0],"type")==0,"zombie location/enum");
var seeds=Arr(f,"seeds");
Assert(N(seeds[1],"slot")==2&&N(seeds[1],"type")==62&&N(seeds[1],"cooldown")==4993&&!B(seeds[1],"ready"),"imitater encoding/cooldown");
Assert(N(seeds[2],"type")==-1&&!B(seeds[2],"ready"),"empty seed slot");
Assert(cache.Captures==1,"no second scan");
b.mSunMoney=999;a.mPlantHealth=200;z.mPosX=90;
var same=Read(1,10,1,10);
Assert(Kind(same)=="unchanged"&&N(same,"sun")==800&&Arr(same,"plants").GetArrayLength()==0&&cache.Captures==1,"same tick immutable");
Assert(N(Read(1,10),"sun")==800&&cache.Captures==1,"same tick full cache");
b.mPlants.Remove(p);b.mPlants.Add(new Plant{ControlId=22});
var delta=Read(1,11,1,10);
Assert(Kind(delta)=="delta"&&!B(delta,"reset")&&N(delta,"baseTick")==10&&N(delta,"sun")==999,"delta metadata");
Assert(IDs(delta,"plants").SequenceEqual(new[]{5,22})&&Arr(delta,"removedPlants")[0].GetInt32()==2,"plant upsert/deletion");
Assert(IDs(delta,"zombies").SequenceEqual(new[]{91}),"position delta");
Assert(cache.Captures==2,"one scan per new tick");
Assert(Kind(Read(1,11,1,10))=="delta"&&cache.Captures==2,"repeat previous-base delta is deterministic");
b.Fog=true;b.mBackground=BackgroundType.Num4Fog;
var fog=Read(1,12,1,11);
Assert(Kind(fog)=="delta"&&B(fog,"enemiesHidden")&&N(fog,"scene")==3,"fog metadata");
Assert(IDs(fog,"zombies").Length==0&&Arr(fog,"removedZombies")[0].GetInt32()==91,"fog deletes previously visible enemy");
Assert(Kind(Read(1,12,1,10))=="full"&&B(Read(1,12,1,10),"reset"),"too old reset");
b.Fog=false;b.mBackground=BackgroundType.Num3Pool;
for(int i=0;i<300;i++)b.mZombies.Add(new Zombie{ControlId=200+i,mPosX=200});
var cut=Read(1,13,1,12);
Assert(Kind(cut)=="full"&&B(cut,"reset")&&!B(cut,"complete")&&B(Arr(cut,"truncated"),"zombies"),"truncation cannot be delta");
Assert(IDs(cut,"zombies").Length==VisibleFrame.MaxZombies,"hard output cap");
Assert(Kind(Read(1,13,1,13))=="full"&&B(Read(1,13,1,13),"reset"),"truncated same tick must reset");
b.mZombies.Clear();
var afterCut=Read(1,14,1,13);
Assert(Kind(afterCut)=="full"&&B(afterCut,"reset")&&B(afterCut,"complete"),"cut previous not usable");
for(int i=0;i<VisibleFrame.ScanBudget+1;i++)b.mZombies.Add(new Zombie{ControlId=500+i,mVisible=false});
var scan=Read(1,15);
Assert(B(Arr(scan,"truncated"),"zombies")&&!B(scan,"complete")&&IDs(scan,"zombies").Length==0,"hard scan cap even excluded rows");
b.Fog=true;var hidden=Read(1,16);
Assert(B(hidden,"complete")&&B(hidden,"enemiesHidden"),"fog skips scan entirely");
b.Fog=false;b.mZombies.Clear();
b.mPlants.Add(new Plant{ControlId=5});
var dup=Read(1,17);
Assert(!B(dup,"complete")&&B(Arr(dup,"truncated"),"plants")&&IDs(dup,"plants").Distinct().Count()==IDs(dup,"plants").Length,"duplicate ID conservative");
b.mPlants.RemoveAt(b.mPlants.Count-1);
b.mPaused=true;var pause=Read(2,17,1,17);
Assert(Kind(pause)=="full"&&B(pause,"reset")&&!B(pause,"active")&&B(pause,"enemiesHidden")&&!B(pause,"complete")&&IDs(pause,"plants").Length==0&&Arr(pause,"seeds").GetArrayLength()==0,"pause clears epoch/hidden");
b.mPaused=false;b.mBackground=BackgroundType.Greenhouse;
var unsupported=Read(3,0,2,17);
Assert(Kind(unsupported)=="full"&&N(unsupported,"scene")==-1,"undefined scene and rollback");
app.mGameScene=GameScenes.Menu;
var menu=Read(4,1,3,0);
Assert(!B(menu,"boardAvailable")&&!B(menu,"complete")&&IDs(menu,"plants").Length==0,"no stale menu contents");
app.mGameScene=GameScenes.Playing;app.mBoard=new Board();
var replacement=Read(4,1,4,1);
Assert(B(replacement,"boardAvailable")&&Kind(replacement)=="full"&&B(replacement,"reset"),"replacement invalidates cursor even same tick");
Console.WriteLine($"PASS VisibleFrame {checks} policy assertions");

cache.Clear();
var neverSent=Read(7,111,7,111);
Assert(Kind(neverSent)=="full"&&B(neverSent,"reset"),"unissued current tick cannot be unchanged");
var lead=JsonSerializer.SerializeToElement(cache.Read(app,7,112,1,10,7,111,33));
Assert(N(lead,"baseTick")==111&&N(lead,"confirmedNextWaveIn")==33,"committed lead belongs to sampled tick");
var sameLead=JsonSerializer.SerializeToElement(cache.Read(app,7,112,1,10,7,112,31));
Assert(N(sameLead,"confirmedNextWaveIn")==33&&Kind(sameLead)=="unchanged","lead immutable same tick");
Console.WriteLine($"PASS VisibleFrame {checks} total policy assertions");

app.mBoard.mPaused=true;
var obscured=Read(7,112,7,112);
Assert(Kind(obscured)=="full"&&B(obscured,"reset")&&!B(obscured,"complete")&&
      IDs(obscured,"zombies").Length==0&&IDs(obscured,"plants").Length==0,"same-tick modal clears cached visible data");
Console.WriteLine($"PASS VisibleFrame {checks} policy assertions including same-tick obscuration");

app.mBoard.mPaused=false;cache.Clear();
int demandCalls=0;Func<object> query=()=>{demandCalls++;return new{available=true,rows=Array.Empty<object>()};};
var ordinaryFrame=Read(8,120);
Assert(demandCalls==0&&ordinaryFrame.GetProperty("plantReject").ValueKind==JsonValueKind.Null,"ordinary frame never captures reject table");
JsonElement RequestReject(int t,long? e=null,int? bt=null)=>JsonSerializer.SerializeToElement(cache.Read(app,8,t,1,10,e,bt,rejectFactory:query));
var rejectFrame=RequestReject(120,8,120);
Assert(Kind(rejectFrame)=="full"&&B(rejectFrame,"reset")&&demandCalls==1,"explicit profile switch full capture");
var repeated=RequestReject(120,8,120);
Assert(Kind(repeated)=="unchanged"&&demandCalls==1,"no duplicate same-tick reject scan");
var again=RequestReject(121,8,120);
Assert(Kind(again)=="delta"&&demandCalls==2,"one explicit capture per observed tick");
_ = Read(8,122);
Assert(demandCalls==2,"ordinary profile again no reject work");
Console.WriteLine($"PASS VisibleFrame {checks} total including opt-in rejection observation");

cache.Clear();b=app.mBoard;b.mPlants.Clear();b.mBackground=BackgroundType.Num3Pool;b.Fog=false;
var cob=new Plant{ControlId=700,mRow=1,mPlantCol=2,mSeedType=SeedType.Cobcannon,mState=PlantState.CobcannonReady};
b.mPlants.Add(cob);
var readyCob=Read(9,1);
Assert(B(Arr(readyCob,"plants")[0],"cobReady"),"native visible ready cannon");
cob.mState=PlantState.CobcannonArming;
var recovering=Read(9,2,9,1);
Assert(Kind(recovering)=="delta"&&!B(Arr(recovering,"plants")[0],"cobReady"),"ready transition is atomic plant delta");
cob.mState=PlantState.CobcannonReady;cob.OnGround=false;
Assert(!B(Arr(Read(9,3),"plants")[0],"cobReady"),"off-ground cannon not ready");
cob.OnGround=true;
b.Fog=true;b.mBackground=BackgroundType.Num4Fog;b.mGridCelFog[0,0]=1;
Assert(Arr(Read(9,4),"plants")[0].GetProperty("cobReady").ValueKind==JsonValueKind.Null,"fog suppresses cannon readiness");
Console.WriteLine($"PASS VisibleFrame {checks} total including cannon readiness");

// Explicit query profile only; exact mechanics projection is independently
// compared with native readiness in the resource-backed test.
cache.Clear();b=app.mBoard;b.Fog=false;b.mBackground=BackgroundType.Num3Pool;
b.mPlants.Clear();var p9=new Plant{ControlId=900,mRow=1,mPlantCol=2,mSeedType=SeedType.Cobcannon,mState=PlantState.CobcannonArming,mStateCountdown=500,
 mBodyReanimID=new Reanimation{mActive=true,mAnimRate=12f,mFrameCount=15}};
b.mPlants.Add(p9);
JsonElement ReadCob(int t,long? e=null,int? bt=null)=>JsonSerializer.SerializeToElement(cache.Read(app,10,t,1,1,e,bt,includeCobCooldown:true));
Assert(Arr(Read(10,1),"plants")[0].GetProperty("cobCooldown").ValueKind==JsonValueKind.Null,"ordinary frame skips recovery calculation");
var c9=ReadCob(1,10,1);
Assert(Kind(c9)=="full"&&B(c9,"cobCooldown")&&N(Arr(c9,"plants")[0],"cobCooldown")==625,"opt-in current arming countdown and single precision charge");
p9.mStateCountdown--;var d9=ReadCob(2,10,1);
Assert(Kind(d9)=="delta"&&N(Arr(d9,"plants")[0],"cobCooldown")==624,"exact one tick countdown delta");
p9.mState=PlantState.CobcannonLoading;p9.mBodyReanimID.mAnimTime=1f;p9.mBodyReanimID.mLoopCount=1;
Assert(N(Arr(ReadCob(3),"plants")[0],"cobCooldown")==1,"held loop becomes ready next stock update");
p9.mState=PlantState.CobcannonReady;
Assert(N(Arr(ReadCob(4),"plants")[0],"cobCooldown")==0,"ready recovery zero");
p9.OnGround=false;
Assert(Arr(ReadCob(5),"plants")[0].GetProperty("cobCooldown").ValueKind==JsonValueKind.Null,"off-ground unknown recovery");
Assert(CobCooldownProjection.AnimationSteps(float.NaN,12,15,.01f,0)==null&&CobCooldownProjection.AnimationSteps(0,0,15,.01f,0)==null,"invalid animation fails closed");
Console.WriteLine($"PASS VisibleFrame {checks} total including exact cannon cooldown profile");

b.mSeedBank.mNumPackets=1;
b.mSeedBank.mSeedPackets[0]=new SeedPacket{mPacketType=SeedType.Cobcannon};
var noPrice=Read(11,1);
Assert(Arr(noPrice,"seeds")[0].GetProperty("cost").ValueKind==JsonValueKind.Null,"ordinary profile skips seed price");
var price=JsonSerializer.SerializeToElement(cache.Read(app,11,1,1,1,includeCobCooldown:true));
Assert(N(Arr(price,"seeds")[0],"cost")==550,"opt-in actual displayed upgrade price");
Console.WriteLine($"PASS VisibleFrame {checks} total including visible repair price");

cache.Clear();b=app.mBoard;b.Fog=false;b.mBackground=BackgroundType.Num3Pool;p9.OnGround=true;p9.mX=115;p9.mY=87;
JsonElement Geo(int t,long? e=null,int? bt=null)=>JsonSerializer.SerializeToElement(cache.Read(app,12,t,1,1,e,bt,includePlantGeometry:true));
Assert(Arr(Read(12,1),"plants")[0].GetProperty("geometry").ValueKind==JsonValueKind.Null,"ordinary profile does not expose plant geometry");
Assert(Arr(Read(12,1),"plants")[0].GetProperty("position").ValueKind==JsonValueKind.Null,"ordinary visibility profile skips plant actual coordinates");
var g12=Geo(1,12,1);Assert(Kind(g12)=="full"&&B(g12,"plantGeometry")&&N(Arr(g12,"plants")[0].GetProperty("geometry"),"effectiveDefenseWidth")==140,"opt-in actual plant rectangle");
Assert(N(Arr(g12,"plants")[0].GetProperty("position"),"x")==p9.mX&&N(Arr(g12,"plants")[0].GetProperty("position"),"y")==p9.mY,"opt-in native actual plant coordinates");
p9.mPlantCol=3;var g13=Geo(2,12,1);Assert(Kind(g13)=="delta"&&N(Arr(g13,"plants")[0].GetProperty("geometry"),"effectiveDefenseLeft")==290,"geometry movement delta");
b.Fog=true;b.mBackground=BackgroundType.Num4Fog;b.mGridCelFog[0,0]=1;var hiddenGeo=Geo(2,12,2);
Assert(Kind(hiddenGeo)=="full"&&Arr(hiddenGeo,"plants")[0].GetProperty("geometry").ValueKind==JsonValueKind.Null,"same-tick obscuration invalidates visible defense rectangle");
Assert(Arr(hiddenGeo,"plants")[0].GetProperty("position").ValueKind==JsonValueKind.Null,"same-tick obscuration masks plant coordinates");
Console.WriteLine($"PASS VisibleFrame {checks} total including opt-in plant geometry, position, delta and same-tick fog");

cache.Clear();b.Fog=false;b.mBackground=BackgroundType.Num3Pool;
var grid0=JsonSerializer.SerializeToElement(cache.Read(app,13,1,1,1,includePlantGeometry:true));
Assert(grid0.GetProperty("gridCenters").ValueKind==JsonValueKind.Null,"geometry alone does not calculate grid center table");
var grid1=JsonSerializer.SerializeToElement(cache.Read(app,13,1,1,1,13,1,includePlantGeometry:true,includeGridCenters:true));
Assert(Kind(grid1)=="full"&&Arr(grid1,"gridCenters").GetArrayLength()==54,"explicit request invalidates cache and emits 54 grid points");
Assert(N(Arr(grid1,"gridCenters")[8],"x")==b.GridToPixelX(8,0)+40&&N(Arr(grid1,"gridCenters")[8],"y")==b.GridToPixelY(8,0)+40,"native center result");
b.Fog=true;b.mBackground=BackgroundType.Num4Fog;b.mGridCelFog[0,0]=1;
var grid2=JsonSerializer.SerializeToElement(cache.Read(app,13,1,1,1,13,1,includePlantGeometry:true,includeGridCenters:true));
Assert(Kind(grid2)=="full"&&Arr(grid2,"gridCenters")[0].GetProperty("x").ValueKind==JsonValueKind.Null&&Arr(grid2,"gridCenters")[0].GetProperty("y").ValueKind==JsonValueKind.Null,"current fog hides center data");
Console.WriteLine($"PASS VisibleFrame {checks} total including opt-in native grid projection");
