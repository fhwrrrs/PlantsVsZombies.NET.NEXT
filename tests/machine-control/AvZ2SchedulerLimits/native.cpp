// First-party QA strategy only. No third-party code.
// Real observed frames; no hardcoded tick or invented receipt.
#include <avz.h>
#include <cassert>
#include <cstdio>
namespace {
int phase=0,finished=0,dispatchTick=-1;
long long request=0;
void batch(){
    for(int i=0;i<96;++i) ACoLaunch([]() -> ACoroutine {++finished;co_return;});
}
AOnBeforeTick({
    if(phase==1){
        assert(finished==96);
        batch();
        assert(finished==192);
        ACard(ASUNFLOWER,2,5);
        request=AvZNext::LastRequestId();
        dispatchTick=AGetMainObject()->GameClock();
        phase=2;
    }else if(phase==2){
        const auto* ack=AvZNext::Ack(request);
        if(!ack)return;
        assert(ack->result=="planted"&&ack->observedTick==dispatchTick);
        assert(AGetMainObject()->GameClock()>dispatchTick);
        assert(AGetPlantIndex(2,5,ASUNFLOWER)>=0);
        std::fprintf(stderr,"LIMITS_NATIVE_PASS phase=2 completed=%d receipt=%lld dispatch=%d observed=%d plant=present\n",
                     finished,request,dispatchTick,AGetMainObject()->GameClock());
        AvZNext::RequestStop();
    }
});
AOnAfterTick({
    if(phase==0){batch();phase=1;}
});
}
void AScript(){}
