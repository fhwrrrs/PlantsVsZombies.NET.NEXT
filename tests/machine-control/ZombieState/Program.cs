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
JsonElement Z(JsonElement f,int id)=>Rows(f).EnumerateArray().Single(x=>x.GetProperty("id").GetInt32()==id);
bool Unknown(JsonElement z,string key)=>z.GetProperty(key).ValueKind==JsonValueKind.Null;
var a=new Zombie{ControlId=11,mRow=1,mPosX=500,mPosY=234.5f,mZombiePhase=ZombiePhase.JackInTheBoxRunning,mPhaseCounter=900,
  mBodyReanimID=new Reanimation{mActive=true,mFrameCount=33,mAnimTime=.25f}};
var g=new Zombie{ControlId=12,mRow=4,mPosX=500,mPosY=420,mZombiePhase=ZombiePhase.GargantuarSmashing,mPhaseCounter=567,
  mBodyReanimID=new Reanimation{mActive=true,mFrameCount=33,mAnimTime=.42f}};
b.mZombies.AddRange(new[]{a,g,new Zombie{ControlId=13,mPosX=900,mPhaseCounter=10,mZombiePhase=ZombiePhase.JackInTheBoxPopping},
    new Zombie{ControlId=14,mPosX=300,mVisible=false,mZombiePhase=ZombiePhase.GargantuarSmashing}});
var first=F(10);
Require(Rows(first).GetArrayLength()==2,"existing visible gate");
var running=Z(first,11);var smash=Z(first,12);
Require(running.GetProperty("state").GetInt32()==15&&running.GetProperty("ordinate").GetSingle()==234.5f,"historical running phase and native y");
Require(Unknown(running,"stateCountdown")&&Unknown(running,"circulationRate"),"no unopened jack future timer or unestablished animation");
Require(smash.GetProperty("state").GetInt32()==70&&smash.GetProperty("circulationRate").GetSingle()==.42f&&Unknown(smash,"stateCountdown"),"historical hammer state real animation no fabricated countdown");
g.mBodyReanimID.mAnimTime=.5f;a.mZombiePhase=ZombiePhase.JackInTheBoxPopping;a.mPhaseCounter=110;
Require(Z(F(10),12).GetProperty("circulationRate").GetSingle()==.42f&&cache.Captures==1,"same tick immutable");
var delta=F(11,10);
Require(delta.GetProperty("kind").GetString()=="delta"&&Z(delta,11).GetProperty("state").GetInt32()==16&&Z(delta,11).GetProperty("stateCountdown").GetInt32()==110,"visible jack cue phase delta");
Require(Z(delta,12).GetProperty("circulationRate").GetSingle()==.5f,"animation-only delta");
a.mPhaseCounter=109;g.mBodyReanimID.mActive=false;
Require(Z(F(12),11).GetProperty("stateCountdown").GetInt32()==109&&Unknown(Z(F(12),12),"circulationRate"),"actual countdown and dead/inactive animation unavailable");
a.mPhaseCounter=999;g.mZombiePhase=(ZombiePhase)500;
Require(Unknown(Z(F(13),11),"stateCountdown")&&Unknown(Z(F(13),12),"state"),"invalid source data unavailable");
b.Fog=true;Require(F(13,13).GetProperty("enemiesHidden").GetBoolean()&&Rows(F(13)).GetArrayLength()==0,"same tick fog invalidates");
b.Fog=false;app.Storm=true;Require(Rows(F(14)).GetArrayLength()==0,"storm hidden");
Console.WriteLine($"PASS {n} state projection assertions");
