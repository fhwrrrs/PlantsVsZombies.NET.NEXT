#include "avz.h"
#include <cassert>
// Independent legal QA script, native projectile/state traces are checked by host.
void AScript(){
 aCobManager.SetList({{1,3},{5,3}});
 aCobManager.SetSequentialMode(ACobManager::SPACE);
 static long long timed=0,first=0,recover=0,parallel=0;
 static bool scheduled=false,firstFired=false;
 static int retries=0;
 AConnect([]{return AGetMainObject()->GameClock()>700;},[]{
   if(scheduled)return;
   auto a=AGetPlantPtr(1,3,ACOB_CANNON),b=AGetPlantPtr(5,3,ACOB_CANNON);
   if(!a||!b||a->ObservedCobReady()!=true||b->ObservedCobReady()!=true)return;
   timed=AvZNext::ScheduleRawFire(ATime(1,-95),1,3,2,7.70f);
   scheduled=true;
   std::cerr<<"COBQA EXACT request="<<timed<<'\n';
 });
 AConnect([]{return scheduled&&!first&&AvZNext::Ack(timed);},[]{
   assert(AvZNext::Ack(timed)->result=="fired");
   aCobManager.SetNext(1);
   // Fire other source immediately using independent priority list.
   assert(aCobManager.Fire(4,8.80f)==-1); // first cannon still cooling, SPACE must not skip
   aCobManager.SetNext(2);
   assert(aCobManager.Fire(4,8.80f)==1);
   first=AvZNext::LastRequestId();
 });
 AConnect([]{return first&&!firstFired&&AvZNext::Ack(first);},[]{
   if(AvZNext::Ack(first)->result=="expired-observation"){assert(++retries<=5);first=0;return;}
   assert(AvZNext::Ack(first)->result=="fired");firstFired=true;
   // Native identity-scoped waiting: two cooling cobs are distinguishable in SPACE.
   aCobManager.SetNext(1);assert(aCobManager.RecoverFire(2,7.70f)==0);
   recover=AvZNext::LastRequestId();
   aCobManager.SetNext(2);assert(aCobManager.RecoverFire(4,8.80f)==1);
   parallel=AvZNext::LastRequestId();
 });
 AConnect([]{return recover&&AvZNext::Ack(recover)&&AvZNext::Ack(recover)->result=="expired-observation";},[]{
   assert(++retries<=5);aCobManager.SetNext(1);assert(aCobManager.RecoverFire(2,7.70f)==0);recover=AvZNext::LastRequestId();
 });
 AConnect([]{return parallel&&AvZNext::Ack(parallel)&&AvZNext::Ack(parallel)->result=="expired-observation";},[]{
   assert(++retries<=5);aCobManager.SetNext(2);assert(aCobManager.RecoverFire(4,8.80f)==1);parallel=AvZNext::LastRequestId();
 });
 AConnect([]{return recover&&parallel&&AvZNext::Ack(recover)&&AvZNext::Ack(parallel)&&AvZNext::Pending()==0;},[]{
   assert(AvZNext::Ack(recover)->result=="fired"&&AvZNext::Ack(parallel)->result=="fired");
   auto t0=AvZNext::Ack(timed)->observedTick, t1=AvZNext::Ack(first)->observedTick;
   auto t2=AvZNext::Ack(recover)->observedTick,t3=AvZNext::Ack(parallel)->observedTick;
   assert(t2>t0+3000&&t3>t1+3000);
   std::cerr<<"COBQA FIRES "<<t0<<' '<<t1<<' '<<t2<<' '<<t3<<'\n';
   AvZNext::RequestStop();
 });
}
