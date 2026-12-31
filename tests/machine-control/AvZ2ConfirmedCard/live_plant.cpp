// Source form is intentional: the source mapper must opt into the read-only borrow.
#include <avz.h>
#include <cassert>
#include <iostream>
void AScript(){
    AConnect([]{return true;},[old=-1,now=-1,id=-1,last=static_cast<const APlant*>(nullptr)]() mutable{
        int t=AGetMainObject()->GameClock();
        if(now<0){
            now=t;old=AGetPlantPtr(2,3,AWALL_NUT)->Id();
            AShovel(2,3);
            auto* p=ACard(ASUNFLOWER,2,3);
            assert(p&&p->Id()!=old&&p->Hp()>0&&!p->IsSleeping()&&p->Type()==ASUNFLOWER&&p->Row()==1&&p->Col()==2);
            last=p;id=p->Id();
            auto ack=AvZNext::Ack(AvZNext::LastRequestId());
            assert(ack&&ack->observedTick==now&&ack->plantIdentity==id&&ack->result=="planted");
            const auto* cool=ACard(ASUNFLOWER,2,3);
            assert(!cool&&AvZNext::Ack(AvZNext::LastRequestId())->result=="seed-not-ready");
            const auto* illegal=ACard(APEASHOOTER,3,1);
            assert(!illegal&&AvZNext::Ack(AvZNext::LastRequestId())->result.starts_with("illegal-cell:"));
            const auto* slot=ACard(9,1,1);
            assert(slot&&slot->Type()==APEASHOOTER&&slot->Id()!=id&&p->Id()==id);
            assert(!AGetPlantPtr(2,3,ASUNFLOWER)); // original frame not mutated
        } else {
            assert(t==now+1&&AGetPlantPtr(2,3,ASUNFLOWER)->Id()==id);
            bool rejected=false;try{(void)last->Hp();}catch(const std::logic_error&){rejected=true;}
            assert(rejected);
            std::cerr<<"PLANTVIEW confirmed fresh "<<id<<" not old "<<old<<"; next-tick borrow rejected\n";
            AvZNext::RequestStop();
        }
    });
}
