using System;
using Lawn.MachineControl;
using O=Lawn.MachineControl.CooperativeTick.Outcome;
class Check {
 static int n;
 static void A(bool ok){n++;if(!ok)throw new Exception("clock assertion "+n);}
 static void Main(){
  var g=new CooperativeTick(10001);A(g.Period==101);
  g.BeginIfNeeded(1000);
  A(g.Assess(1100,true,true,true,true)==O.Wait);
  A(g.Assess(1101,true,true,true,true)==O.Commit);
  A(g.Assess(900,true,true,true,true)==O.Wait);
  A(g.Assess(5000,true,false,true,true)==O.Wait);
  A(g.Assess(5000,true,false,false,true)==O.Cancel);
  A(g.Assess(5000,true,false,true,false)==O.Cancel);
  A(g.Assess(5000,false,true,true,true)==O.Cancel);
  g.MarkActualStart(1000000);
  g.BeginIfNeeded(1000001);
  A(g.Assess(1000100,true,true,true,true)==O.Wait);
  A(g.Assess(1000101,true,true,false,false)==O.Commit);
  // A long present does not earn credits for a later burst.
  g.MarkActualStart(2000000);
  A(g.Assess(2000000,true,true,true,true)==O.Wait);
  for(int i=1;i<=10000;i++){
   long at=2000000L+i*101;
   A(g.Assess(at-1,true,true,true,true)==O.Wait);
   A(g.Assess(at,true,true,true,true)==O.Commit);
   g.MarkActualStart(at);
  }
  foreach(int pace in new[]{50,100,500,1000,2000,10000}){
   long period=g.PeriodFor(pace);
   A(period*pace>=10001*10&&(period-1)*pace<10001*10);
   g.MarkActualStart(3000000);
   A(g.Assess(3000000+period-1,true,true,true,true,pace)==O.Wait);
   A(g.Assess(3000000+period,true,true,true,true,pace)==O.Commit);
  }
  foreach(int invalid in new[]{0,49,10001}){bool bad=false;try{g.PeriodFor(invalid);}catch(ArgumentOutOfRangeException){bad=true;}A(bad);}
  g.Reset();g.BeginIfNeeded(10);A(g.Assess(10,true,true,true,true)==O.Wait);
  bool threw=false;try{_=new CooperativeTick(0);}catch(ArgumentOutOfRangeException){threw=true;}A(threw);
  Console.WriteLine($"PASS {n} cooperation/monotonic clock assertions.");
 }
}
