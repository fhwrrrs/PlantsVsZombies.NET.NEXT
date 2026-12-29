#include <avz.h>
#include <cassert>
#include <cstdlib>
void AScript(){
 bool fog=std::getenv("QA_HELD_REMOVAL_FOG")!=nullptr;
 bool full=std::getenv("QA_HELD_REMOVAL_FULL_PLANTS")!=nullptr;
 bool ambiguous=std::getenv("PVZ_HELD_REMOVAL_AMBIGUOUS_QA")!=nullptr;
 AConnect([]{return true;},[fog,ambiguous,full,done=false,kept=-1,initial=-1,base=-1]()mutable{
   const int t=AGetMainObject()->GameClock();
   if(!done){
     assert(AvZNext::LastRequestId()==0);
     if(ambiguous){
       int live=0;for(auto& p:aAlivePlantFilter)if(p.Row()==1&&p.Col()==0&&p.Type()==ASUNFLOWER)++live;
       assert(live==2);
       auto r=AvZNext::HeldPriorityShovel(2,1);
       assert(r.status=="ambiguous"&&!r.request&&AvZNext::LastRequestId()==0);
       AvZNext::RequestStop();return;
     }
     if(fog){
       auto h=AvZNext::HeldPriorityShovel(1,9);
       assert(h.status=="hidden"&&!h.request&&AvZNext::LastRequestId()==0);
       auto e=AvZNext::HeldPriorityShovel(1,1);
       assert(!e.request&&e.status=="empty");
       AvZNext::RequestStop();return;
     }
     if(t<1)return;
     auto existing=AGetPlantPtr(2,4,APEASHOOTER), shell=AGetPlantPtr(2,4,APUMPKIN);
     assert(existing&&shell&&!AGetPlantPtr(1,1,ASUNFLOWER)&&!AGetPlantPtr(1,2,APEASHOOTER));
     if(full){assert(existing->HpMax()==300&&shell->HpMax()==4000);}
     initial=existing->Id();base=shell->Id();
     ACard(ASUNFLOWER,1,1);ACard(APEASHOOTER,1,2);
     assert(AvZNext::LastRequestId()==2);
     auto r=AvZNext::HeldPriorityShovel(1,1);
     assert(r.request==3&&r.type==ASUNFLOWER&&r.identity!=initial&&r.identity!=base&&r.result=="shoveled"&&AvZNext::Ack(3));
     assert(!AGetPlantPtr(1,1,ASUNFLOWER)); // ordinary view unchanged
     auto e=AvZNext::HeldPriorityShovel(1,1);
     assert(!e.request&&e.status=="empty"&&AvZNext::LastRequestId()==3);
     ARemovePlant(2,4);
     assert(AvZNext::LastRequestId()==4&&AvZNext::Ack(4)&&AvZNext::Ack(4)->result=="shoveled");
     ARemovePlant(2,4,std::vector<int>{APUMPKIN});
     assert(AvZNext::LastRequestId()==5&&AvZNext::Ack(5)&&AvZNext::Ack(5)->result=="shoveled");
     done=true;
   } else {
     auto p=AGetPlantPtr(1,2,APEASHOOTER);
     assert(p&&!AGetPlantPtr(1,1,ASUNFLOWER)&&!AGetPlantPtr(2,4,APEASHOOTER)&&!AGetPlantPtr(2,4,APUMPKIN));
     if(full)assert(p->HpMax()==300);
     if(kept<0){
       kept=p->Id();
       assert(AvZNext::Ack(1)&&AvZNext::Ack(1)->result=="planted"&&AvZNext::Ack(2)&&AvZNext::Ack(2)->result=="planted");
       ACard(ASUNFLOWER,1,2);auto prefix=AvZNext::LastRequestId();
       auto blocked=AvZNext::HeldPriorityShovel(1,2);
       assert(!blocked.request&&blocked.status=="prefix-failed"&&AvZNext::LastRequestId()==prefix);
       return;
     }
     assert(p->Id()==kept);
     auto ack=AvZNext::Ack(6);assert(ack&&ack->result!="planted");
     AvZNext::RequestStop();
   }
 });
}
