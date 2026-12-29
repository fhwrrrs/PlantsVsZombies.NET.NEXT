// Independently authored old-style boolean planting uses, converted before compilation.
#include <avz.h>
#include <cassert>
#include <iostream>
void AScript(){
    AConnect([]{return true;},[first=-1,shovel=0LL,plant=0LL,old=-1]()mutable{
        int now=AGetMainObject()->GameClock();
        if(first<0){
            first=now;
            auto* original=AGetPlantPtr(2,3,AWALL_NUT);
            assert(original);old=original->Id();
            AShovel(2,3);shovel=AvZNext::LastRequestId();
            assert(!AvZNext::Ack(shovel));
            if(ACard(ASUNFLOWER,2,3)!=nullptr){
                plant=AvZNext::LastRequestId();
                const auto* ack=AvZNext::Ack(plant);
                assert(ack&&ack->result=="planted"&&ack->observedTick==now&&!ack->plantIdentity);
            }else throw std::runtime_error("normal native sunflower click rejected after shovel");
            if(ACard(ASUNFLOWER,1,1))throw std::runtime_error("cooldown incorrectly succeeded");
            assert(AvZNext::Ack(AvZNext::LastRequestId())->result=="seed-not-ready");
            if(ACard(ACOB_CANNON,1,1))throw std::runtime_error("unselected card incorrectly succeeded");
            assert(AvZNext::Ack(AvZNext::LastRequestId())->result=="card-not-selected");
            if(ACard(APEASHOOTER,3,1))throw std::runtime_error("water without lily incorrectly succeeded");
            assert(AvZNext::Ack(AvZNext::LastRequestId())->result.starts_with("illegal-cell:"));
            if(ACard(9,1,1)){assert(AvZNext::Ack(AvZNext::LastRequestId())->result=="planted");}
            else throw std::runtime_error("normal native selected slot not planted");
            // Success is an actual held tick native action ACK; the C++ frame
            // remains the same pre-action observation, not a magic fresh pointer.
            assert(AGetPlantPtr(2,3,AWALL_NUT)->Id()==old);
            assert(!AGetPlantPtr(2,3,ASUNFLOWER));
            std::cerr<<"CONFCARDQA native action success/rejection sequence tick "<<now<<" old observation only\n";
        }else{
            assert(now==first+1);
            auto r=AvZNext::Ack(shovel);
            assert(r&&r->result=="shoveled"&&r->observedTick==first);
            auto* sunflower=AGetPlantPtr(2,3,ASUNFLOWER);
            assert(sunflower&&sunflower->Id()!=old);
            assert(!AGetPlantPtr(2,3,AWALL_NUT)&&AGetPlantPtr(1,1,APEASHOOTER));
            assert(AvZNext::Ack(plant)->result=="planted");
            std::cerr<<"CONFCARDQA next true visible plant id "<<sunflower->Id()<<" replaced old id "<<old<<'\n';
            AvZNext::RequestStop();
        }
    });
}
