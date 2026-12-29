using System;
using System.Text.Json;
using Lawn;
using Lawn.MachineControl;

// State-only doubles: exercise production projection and cache, not native timing.
var cache=new VisibleFrame(); var app=new LawnApp();var b=app.mBoard;var bank=b.mSeedBank;
int checks=0;
void Assert(bool value,string what){checks++;if(!value)throw new Exception(what);}
JsonElement Read(int tick,long? e=null,int? baseTick=null)=>JsonSerializer.SerializeToElement(cache.Read(app,1,tick,1,10,e,baseTick));
JsonElement Slot(JsonElement f,int i)=>f.GetProperty("seeds")[i];
int I(JsonElement j,string n)=>j.GetProperty(n).GetInt32();
bool B(JsonElement j,string n)=>j.GetProperty(n).GetBoolean();
bool Unknown(JsonElement j)=>j.GetProperty("active").ValueKind==JsonValueKind.Null&&
 j.GetProperty("initialCd").ValueKind==JsonValueKind.Null&&j.GetProperty("elapsedCd").ValueKind==JsonValueKind.Null;
bank.mNumPackets=5;
var ready=new SeedPacket{mPacketType=SeedType.Peashooter,mActive=true,mRefreshTime=750,mRefreshCounter=0,Ready=false}; // no sun, still active
var ice=new SeedPacket{mPacketType=SeedType.Imitater,mImitaterType=SeedType.Iceshroom,mActive=false,mRefreshing=true,mRefreshTime=5000,mRefreshCounter=7,Ready=false};
bank.mSeedPackets[0]=ready;bank.mSeedPackets[1]=ice;
bank.mSeedPackets[2]=new SeedPacket{mPacketType=SeedType.None,mActive=true};
bank.mSeedPackets[3]=null;
bank.mSeedPackets[4]=new SeedPacket{mPacketType=SeedType.Peashooter,mActive=false,mRefreshCounter=8,mRefreshTime=7,mRefreshing=true,Ready=false};
var first=Read(10);
Assert(!B(Slot(first,0),"ready")&&B(Slot(first,0),"active"),"cost readiness distinct from native active");
Assert(I(Slot(first,0),"initialCd")==750&&I(Slot(first,0),"elapsedCd")==0&&I(Slot(first,0),"cooldown")==0,"ready packet retained actual raw fields");
Assert(I(Slot(first,1),"type")==62&&!B(Slot(first,1),"active"),"imitater combined game wire unchanged");
Assert(I(Slot(first,1),"initialCd")==5000&&I(Slot(first,1),"elapsedCd")==7&&I(Slot(first,1),"cooldown")==4993,"elapsed and initial not derived guess");
Assert(Unknown(Slot(first,2))&&Unknown(Slot(first,3))&&Unknown(Slot(first,4)),"empty/null/corrupt slots explicitly unknown");
ice.mRefreshCounter=5000;
var same=Read(10,1,10);
Assert(I(Slot(same,1),"elapsedCd")==7,"same tick immutable");
var edge=Read(11,1,10);
Assert(edge.GetProperty("kind").GetString()=="delta"&&I(Slot(edge,1),"cooldown")==0&&!B(Slot(edge,1),"active")&&
 I(Slot(edge,1),"initialCd")-I(Slot(edge,1),"elapsedCd")+1==1,"native > threshold leaves one tick even legacy remaining zero");
ice.mActive=true;ice.mRefreshing=false;ice.mRefreshCounter=0;ice.Ready=false;
var recycled=Read(12,1,11);
Assert(B(Slot(recycled,1),"active")&&!B(Slot(recycled,1),"ready")&&I(Slot(recycled,1),"initialCd")==5000,"cooldown complete but affordability false");
ice.mActive=false;ice.mRefreshTime=0;ice.mRefreshing=false;
var held=Read(13);
Assert(!B(Slot(held,1),"active")&&I(Slot(held,1),"initialCd")==0&&I(Slot(held,1),"elapsedCd")==0,"raw deactivated fields preserved, no deadline promise");
ice.mRefreshTime=int.MaxValue;ice.mRefreshCounter=0;
var overflow=Read(14);Assert(Unknown(Slot(overflow,1)),"overflow risk unavailable");
b.Conveyor=true;var conveyor=Read(15);Assert(Unknown(Slot(conveyor,0))&&!B(Slot(conveyor,0),"ready"),"moving conveyor has no fixed cooldown observation");
b.mPaused=true;var paused=Read(16);Assert(paused.GetProperty("seeds").GetArrayLength()==0,"paused no card state");
Assert(cache.Captures==7,"one demand capture per new tick; no same-tick extra");
b.mPaused=false;b.Conveyor=false;bank.mVisible=false;
var hiddenBank=Read(17);Assert(!B(hiddenBank,"complete")&&B(hiddenBank.GetProperty("truncated"),"seeds")&&Unknown(Slot(hiddenBank,0))&&I(Slot(hiddenBank,0),"type")==-1,"hidden bank is unknown not absent");
bank.mVisible=true;ready.mVisible=false;
var hiddenSlot=Read(18);Assert(!B(hiddenSlot,"complete")&&Unknown(Slot(hiddenSlot,0)),"hidden occupied slot invalidates completeness");
Console.WriteLine($"PASS SeedCooldown {checks} projection, boundary, unavailable, cache, and native-active assertions");
