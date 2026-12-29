using System;
using System.Linq;
using System.Text.Json;
using Lawn;
using Lawn.MachineControl;

var cache=new VisibleFrame();
var app=new LawnApp();var b=app.mBoard;
int n=0;
void Require(bool condition,string why){n++;if(!condition)throw new Exception(why);}
JsonElement F(int t,int? old=null)=>JsonSerializer.SerializeToElement(cache.Read(app,1,t,1,10,old.HasValue?1:null,old));
JsonElement Rows(JsonElement f)=>f.GetProperty("zombies");
int V(JsonElement f,string key)=>Rows(f)[0].GetProperty(key).GetInt32();
var a=new Zombie{ControlId=11,mRow=1,mPosX=500,mZombieAge=17,mChilledCounter=100,mIceTrapCounter=20,mButteredCounter=0};
b.mZombies.AddRange(new[]{a,
 new Zombie{ControlId=12,mPosX=900,mZombieAge=999},
 new Zombie{ControlId=13,mVisible=false,mZombieAge=333},
 new Zombie{ControlId=14,mZombiePhase=ZombiePhase.DiggerTunneling,mZombieAge=999},
 new Zombie{ControlId=15,mDead=true,mZombieAge=99}});
var first=F(10);
Require(Rows(first).GetArrayLength()==1&&V(first,"id")==11,"visible identities only");
Require(V(first,"existTime")==17&&V(first,"slowCountdown")==100&&V(first,"freezeCountdown")==20&&V(first,"fixationCountdown")==0,"source fields map exactly");
a.mZombieAge++;a.mChilledCounter--;a.mIceTrapCounter--;
Require(V(F(10),"existTime")==17&&cache.Captures==1,"same tick immutable");
var delta=F(11,10);
Require(delta.GetProperty("kind").GetString()=="delta"&&V(delta,"existTime")==18&&V(delta,"slowCountdown")==99&&V(delta,"freezeCountdown")==19,"timer-only change updates visible delta");
a.mZombieAge=-1;a.mChilledCounter=-1;a.mButteredCounter=-100;
var unknown=Rows(F(12,11))[0];
Require(unknown.GetProperty("existTime").ValueKind==JsonValueKind.Null&&unknown.GetProperty("slowCountdown").ValueKind==JsonValueKind.Null&&unknown.GetProperty("fixationCountdown").ValueKind==JsonValueKind.Null,"invalid source timer not false zero");
b.Fog=true;
var fog=F(12,12);
Require(fog.GetProperty("enemiesHidden").GetBoolean()&&Rows(fog).GetArrayLength()==0,"same tick fog invalidation");
b.Fog=false;
Require(Rows(F(12)).GetArrayLength()==1,"fresh visible frame resumes");
app.Storm=true;
Require(F(13).GetProperty("enemiesHidden").GetBoolean()&&Rows(F(13)).GetArrayLength()==0,"storm entirely hidden");
app.Storm=false;b.mPaused=true;
Require(Rows(F(13)).GetArrayLength()==0,"pause returns no timers");
Console.WriteLine($"PASS {n} zombie timer projection assertions");
