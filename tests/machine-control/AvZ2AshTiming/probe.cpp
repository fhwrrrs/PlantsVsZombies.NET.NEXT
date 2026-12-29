#include <avz.h>
#include <cassert>
#ifndef QA_NIGHT
#define QA_NIGHT 0
#endif
void AScript(){
 aItemCollector.Stop();
 AConnect(ATime(1,-1000),[]{ACard(ACHERRY_BOMB,1,1);});
 AConnect(ATime(1,-700),[]{ACard(AJALAPENO,1,1);});
 AConnect([]{return AGetMainObject()->GameClock()>=3550;},[stage=0,id=0LL,tick=0]() mutable {
   const int now=AGetMainObject()->GameClock();
   if(stage==0&&AGetSeedPtr(AICE_SHROOM)->CanPickUp()){
     ACard(AICE_SHROOM,1,1);id=AvZNext::LastRequestId();tick=now;stage++;return;
   }
   if(stage==1&&now>tick){
     auto* ack=AvZNext::Ack(id);if(!ack)return;assert(ack->result=="planted");
     auto* p=AGetPlantPtr(1,1,AICE_SHROOM);assert(p);
     if constexpr(!QA_NIGHT){assert(p->IsSleeping());id=AvZNext::Detail::r().emitCoffee({1,1},AICE_SHROOM,p->Id());}
     stage++;return;
   }
   if(stage==2&&now>tick+350&&!AGetPlantPtr(1,1,AICE_SHROOM)&&AGetSeedPtr(ADOOM_SHROOM)->CanPickUp()){
     ACard(ADOOM_SHROOM,1,2);id=AvZNext::LastRequestId();tick=now;stage++;return;
   }
   if(stage==3&&now>tick){
     const auto* ack=AvZNext::Ack(id);if(!ack)return;assert(ack->result=="planted");
     auto* p=AGetPlantPtr(1,2,ADOOM_SHROOM);assert(p);
     if constexpr(!QA_NIGHT){
       // Wait until the real coffee packet cools down, then wake exact plant.
       if(!AGetSeedPtr(ACOFFEE_BEAN)->CanPickUp())return;
       assert(p->IsSleeping());id=AvZNext::Detail::r().emitCoffee({1,2},ADOOM_SHROOM,p->Id());
     }
     tick=now;stage++;return;
   }
   if(stage==4&&now>tick+350){auto* ack=AvZNext::Ack(id);if(ack&&ack->result!="planted"){std::cerr<<"ASHQA ordinary wake rejected "<<ack->result<<"\n";AvZNext::RequestStop();return;} if(!AGetPlantPtr(1,2,ADOOM_SHROOM))AvZNext::RequestStop();}
 });
}
