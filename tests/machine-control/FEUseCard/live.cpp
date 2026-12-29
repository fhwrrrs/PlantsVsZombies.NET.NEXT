#include <avz_fe_grid.h>
#include <cassert>
#include <iostream>
#include "fe-reviewed.h"

namespace {
int phase=0;
long long first=0;
int start=-1;
void observeReceipt(long long id,const char* expected){
    auto a=AvZNext::Ack(id);
    assert(a&&a->result==expected);
    std::cerr<<"FE ORIGINAL ACK "<<id<<" "<<a->result<<" tick="<<a->observedTick<<"\n";
}
}

void AScript(){
    aItemCollector.Stop();
    AConnect([]{return true;}, []{
        int tick=AGetMainObject()->GameClock();
        if(start<0){start=tick;return;} // let collector OFF dispatch before scenario
        assert(tick-start<=3500);
        if(phase==0){
            if(AvZNext::Pending()||!AIsSeedUsable(APEASHOOTER)||!AIsSeedUsable(ALILY_PAD))return;
            // The native query must confirm the same open pool cell.
            assert(AAsm::GetPlantRejectType(APEASHOOTER,2,4)==AAsm::NOT_ON_WATER);
            assert(cresc::GridCooldownKnown(3,5)&&cresc::GridCD(3,5)==0);
            first=AvZNext::LastRequestId()+1;
            UseCard(APEASHOOTER,3,5); // exact pinned body: lily first, then wait
            assert(AvZNext::LastRequestId()==first);
            phase=1;return;
        }
        if(phase==1){
            if(AvZNext::Pending()||AvZNext::LastRequestId()<first+1)return;
            assert(AvZNext::LastRequestId()==first+1);
            observeReceipt(first,"planted");
            observeReceipt(first+1,"planted");
            if(AGetPlantIndex(3,5,APEASHOOTER)<0)return;
            assert(AGetPlantIndex(3,5,ALILY_PAD)>=0);
            if(!AIsSeedUsable(ASUNFLOWER))return;
            assert(AAsm::GetPlantRejectType(ASUNFLOWER,2,4)==AAsm::NOT_HERE);
            assert(cresc::GridCD(3,5)==0);
            first=AvZNext::LastRequestId()+1;
            UseCard(ASUNFLOWER,3,5); // exact pinned body: shovel occupant, wait, plant
            assert(AvZNext::LastRequestId()==first);
            phase=2;return;
        }
        if(phase==2){
            if(AvZNext::Pending()||AvZNext::LastRequestId()<first+1)return;
            assert(AvZNext::LastRequestId()==first+1);
            observeReceipt(first,"shoveled");
            observeReceipt(first+1,"planted");
            if(AGetPlantIndex(3,5,ASUNFLOWER)<0)return;
            assert(AGetPlantIndex(3,5,APEASHOOTER)<0&&AGetPlantIndex(3,5,ALILY_PAD)>=0);
            assert(AGetMainObject()->Sun()==1325);
            std::cerr<<"FE ORIGINAL PASS native lily prerequisite + ordinary occupant shovel + coroutine placement\n";
            AvZNext::RequestStop();
        }
    });
}
