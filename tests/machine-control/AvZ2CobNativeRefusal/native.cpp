#include <avz.h>
#include <cassert>
void AScript(){
 static long long first=0,second=0,third=0;
 static int started=-1, retry=-1;
 static bool acknowledged=false;
 AConnect([]{return true;},[]{
  const int tick=AGetMainObject()->GameClock();
  auto* a=AGetPlantPtr(1,3,ACOB_CANNON),*b=AGetPlantPtr(5,3,ACOB_CANNON);
  assert(a&&b);
  if(started<0){
   if(AGetCobRecoverTime(a)!=0||AGetCobRecoverTime(b)!=0)return;
   started=tick;
   ACobManager::RawFire(1,3,2,8.0f);first=AvZNext::LastRequestId();
   ACobManager::RawFire(5,3,5,3.5f);second=AvZNext::LastRequestId();
   return;
  }
  if(!acknowledged){
   auto* x=AvZNext::Ack(first),*y=AvZNext::Ack(second);
   if(!x||!y)return;
   assert(x->result=="fired"&&x->observedTick==started);
   assert((y->result=="cob-target-too-close"||y->result=="cob-target-occluded")&&y->observedTick==started);
   assert(b->ObservedCobReady()==true&&AvZNext::Pending()==0);
   acknowledged=true;
   std::cerr<<"REFUSAL exact ordinary native "<<y->result<<" tick="<<y->observedTick<<" retained source="<<b->Id()<<'\n';
  }
  if(!third&&tick>=started+35){
    assert(b->ObservedCobReady()==true);
    retry=tick;ACobManager::RawFire(5,3,2,8.0f);third=AvZNext::LastRequestId();
  }
  if(third&&AvZNext::Ack(third)){
    auto* z=AvZNext::Ack(third);assert(z->result=="fired"&&z->observedTick==retry);
    if(tick>retry+420)AvZNext::RequestStop();
  }
 });
}
