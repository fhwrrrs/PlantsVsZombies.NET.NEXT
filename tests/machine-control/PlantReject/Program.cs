using System;
using System.Linq;
using Lawn;
using Lawn.MachineControl;

int checks=0;
void Assert(bool good,string why){checks++;if(!good)throw new Exception(why);}
for(int i=0;i<=13;i++)Assert(PlantReject.Code((PlantingReason)i)==i,"original enum "+i);
Assert(PlantReject.Code((PlantingReason)99)==-1,"unknown enum");
var app=new LawnApp();var b=app.mBoard;b.mSeedBank.mNumPackets=4;
b.mSeedBank.mSeedPackets[0]=new SeedPacket{mPacketType=SeedType.Peashooter};
b.mSeedBank.mSeedPackets[1]=new SeedPacket{mPacketType=SeedType.Lilypad};
b.mSeedBank.mSeedPackets[2]=new SeedPacket{mPacketType=SeedType.Imitater,mImitaterType=SeedType.Peashooter};
b.mSeedBank.mSeedPackets[3]=new SeedPacket{mPacketType=SeedType.Cobcannon};
var table=PlantReject.Capture(app);
Assert(table.available&&table.rows.Select(x=>x.type).SequenceEqual(new[]{0,16,47})&&b.Calls==3*54,"only actual selected deduplicated base types");
Assert(table.rows[0].cells.Length==54&&table.rows[0].cells[0]=='0'&&table.rows[0].cells[10]=='2',"native row-major codes");
int prior=b.Calls;b.Fog=true;b.mGridCelFog[5,0]=180;
var fog=PlantReject.Capture(app);
Assert(fog.rows[0].cells.StartsWith("0123?????")&&fog.rows[2].cells[3]=='?', "fog partial column and two-cell cob safety");
Assert(b.Calls-prior==6*(4+4+3),"no native queries for hidden cells");
b.mFogOffset=float.NaN;prior=b.Calls;
var invalid=PlantReject.Capture(app);
Assert(invalid.rows.All(r=>r.cells.All(x=>x=='?'))&&b.Calls==prior,"nonfinite fog geometry unknown");
b.mFogOffset=0;b.Fog=false;
void Reject(string why){int n=b.Calls;var p=PlantReject.Capture(app);Assert(!p.available&&p.rows.Length==0&&b.Calls==n,why);}
app.Storm=true;Reject("storm");app.Storm=false;
app.mTodCheatKeys=true;Reject("cheat");app.mTodCheatKeys=false;
b.mPaused=true;Reject("pause");b.mPaused=false;b.mTimeStopCounter=1;Reject("time stop");b.mTimeStopCounter=0;
b.Conveyor=true;Reject("conveyor");b.Conveyor=false;
b.mSeedBank.mSeedPackets[0].mVisible=false;Reject("hidden card");b.mSeedBank.mSeedPackets[0].mVisible=true;
b.mPlants.Add(new Plant{mVisible=false});Reject("global hidden occupancy, no cell oracle");b.mPlants.Clear();
b.mGridItems.Add(new GridItem{mGridItemType=GridItemType.Crater,mGridItemCounter=0});Reject("transient invisible obstacle");b.mGridItems.Clear();
for(int i=0;i<=PlantReject.MaxNativeObjects;i++)b.mPlants.Add(new Plant());Reject("hard native object budget");
Console.WriteLine($"PASS PlantReject {checks} bounded mapping, masking, fog, and unknown policy assertions");
