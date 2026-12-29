#include <avz.h>
#include <cassert>
void AScript(){
 AConnect([]{return true;},[]{auto tick=AGetMainObject()->GameClock();
   if(tick==5){
     ACard(ASUNFLOWER,1,1);
     const auto before=AvZNext::LastRequestId();
     auto r=AvZNext::HeldPriorityShovel(1,1);
     assert(r.request&&*r.request==before+1&&r.identity==123&&r.type==ASUNFLOWER&&r.result=="shoveled");
     assert(AvZNext::Ack(*r.request)&&AvZNext::Ack(*r.request)->result=="shoveled");
     auto empty=AvZNext::HeldPriorityShovel(1,2);
     assert(!empty.request&&empty.status=="empty"&&AvZNext::LastRequestId()==before+1);
   }else{
     assert(AvZNext::Ack(1)&&AvZNext::Ack(1)->result=="planted");
     AvZNext::RequestStop();
   }
 });
}
