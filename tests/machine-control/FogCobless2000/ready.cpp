// Short independent native high-round repick proof, not a scoring gameplay run.
#include <avz.h>
#include <cassert>
#include <iostream>
namespace {
int stage=0;long long pending=0;int anchor=-1;
const AGrid ice{1,7},pad{4,7};
void step(){
    assert(AvZNext::Hidden()&&AGetMainObject()->Scene()==3);
    if(stage==0){assert(AIsSeedUsable(AICE_SHROOM)&&AIsSeedUsable(ALILY_PAD)&&AIsSeedUsable(AM_DOOM_SHROOM));stage=1;}
    if(ANowWave()!=20)return;
    int rel=ANowTime(20);if(rel==INT_MIN)return;
    if(anchor<0)anchor=AGetMainObject()->GameClock()-rel;
    if(pending){const auto* ack=AvZNext::Ack(pending);if(!ack)return;assert(ack->result=="planted");std::cerr<<"READY_PROOF receipt "<<pending<<" "<<ack->observedTick<<"\n";pending=0;++stage;}
    if(stage==1&&rel>=300){assert(AIsSeedUsable(AICE_SHROOM));ACard(AICE_SHROOM,ice.row,ice.col);pending=AvZNext::LastRequestId();return;}
    if(stage==2&&rel>=400){assert(AIsSeedUsable(ALILY_PAD));ACard(ALILY_PAD,pad.row,pad.col);pending=AvZNext::LastRequestId();return;}
    if(stage==3&&rel>=400&&AGetPlantPtr(pad.row,pad.col,ALILY_PAD)){assert(AIsSeedUsable(AM_DOOM_SHROOM));ACard(AM_DOOM_SHROOM,pad.row,pad.col);pending=AvZNext::LastRequestId();return;}
    if(stage==4&&rel>=1100){assert(!pending&&AvZNext::Pending()==0);std::cerr<<"READY_PROOF stop after three real receipts anchor="<<anchor<<" relative="<<rel<<"\n";AvZNext::RequestStop();stage=5;}
}
}
void AScript(){static ATickRunner runner;runner.Start(step,ATickRunner::ONLY_FIGHT,-1);}
