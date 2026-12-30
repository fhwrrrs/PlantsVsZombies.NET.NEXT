#include <avz.h>
#include <cassert>
void AScript(){
 static long long nowReq=0,futureReq=0;
 static int first=-1;
 AConnect([]{return true;},[]{
  const int tick=AGetMainObject()->GameClock();
  if(first<0){
   auto* a=AGetPlantPtr(1,3,ACOB_CANNON),*b=AGetPlantPtr(5,3,ACOB_CANNON);
   if(!a||!b||AGetCobRecoverTime(a)!=0||AGetCobRecoverTime(b)!=0)return;
   first=tick;
   ACobManager::RawFire(1,3,2,8.8699f);nowReq=AvZNext::LastRequestId();
   futureReq=AvZNext::ScheduleRawFire(ATime(1,-95),5,3,4,8.8699f);
   std::cerr<<"AIM native requests "<<nowReq<<" "<<futureReq<<" at "<<first<<'\n';
  }else{
   const auto* a=AvZNext::Ack(nowReq),*b=AvZNext::Ack(futureReq);
   if(!a||!b)return;
   assert(a->result=="fired"&&a->observedTick==first&&b->result=="fired");
   if(tick>b->observedTick+420){assert(!AvZNext::Pending());AvZNext::RequestStop();}
  }
 });
}
