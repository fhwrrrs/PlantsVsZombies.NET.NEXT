#include <dsl/shorthand.h>
#include <cassert>
#ifndef QA_BASELINE
#define QA_BASELINE 0
#endif
void AScript(){
    aCobManager.SetList({{1,1},{5,6}});
    AConnect([]{return true;},[sent=false,first=-1,rid=0LL]()mutable{
        auto t=AGetMainObject()->GameClock();
        if(!sent){
            assert(AGetMainObject()->Scene()==4);
            auto* a=AGetPlantPtr(1,1,ACOB_CANNON);auto* b=AGetPlantPtr(5,6,ACOB_CANNON);
            if(!a||!b||AGetCobRecoverTime(a)!=0||AGetCobRecoverTime(b)!=0)return;
            // Exercise the actual roof P timeline callback while catching the
            // expected bounds exception. A caught invalid request must not
            // leave a partial legitimate cannon operation behind.
            bool invalid=false;
            try{P(16,8.87f).Entries().front().action();}catch(const std::invalid_argument&){invalid=true;}
            assert(invalid);
            if constexpr(QA_BASELINE){assert(AvZNext::Pending()==1);}
            else{
                assert(!AvZNext::Pending());
                P(4,8.87f).Entries().front().action();
            }
            rid=AvZNext::LastRequestId();first=t;sent=true;
        }else{
            auto* ack=AvZNext::Ack(rid);
            if(ack&&t>first+420){assert(ack->result=="fired"&&ack->observedTick==first+12);AvZNext::RequestStop();}
        }
    });
}
