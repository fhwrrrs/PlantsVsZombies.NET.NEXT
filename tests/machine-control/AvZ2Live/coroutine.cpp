// Self-written coroutine regression, separate from the proven AConnect test.
// Registration creates a suspended C++ coroutine. Its condition, input,
// receipt wait, and relative delay all use real host observation frames.
#include <avz.h>
#include <cassert>
#include <iostream>

namespace { bool registrationReturned=false; }

void AScript()
{
    ACoLaunch([]() -> ACoroutine {
        assert(registrationReturned);
        const int initial=AGetMainObject()->GameClock();
        co_await [initial] {
            return AGetMainObject()->GameClock()>=initial+10 &&
                AGetMainObject()->Sun()==1500 && AIsSeedUsable(ASUNFLOWER) &&
                AGetPlantIndex(1,3)>=0 && AGetPlantIndex(2,5)<0;
        };
        assert(AGetMainObject()->GameClock()>=initial+10);
        ACard(ASUNFLOWER,2,5);
        const auto id=AvZNext::LastRequestId();
        assert(id>0);
        co_await [id] {return AvZNext::Ack(id)!=nullptr;};
        assert(AvZNext::Ack(id)->result=="planted");
        co_await [] {return AGetPlantIndex(2,5,ASUNFLOWER)>=0;};
        assert(AGetMainObject()->Sun()==1450 && !AIsSeedUsable(ASUNFLOWER));
        const int ackFrame=AGetMainObject()->GameClock();
        co_await 12;
        assert(AGetMainObject()->GameClock()>=ackFrame+12);
        // Require six more *distinct* observations, without additional input.
        for(int i=0;i<6;++i)
        {
            int t=AGetMainObject()->GameClock();
            co_await 1;
            assert(AGetMainObject()->GameClock()>t);
        }
        assert(AvZNext::Pending()==0 && AvZNext::LastRequestId()==id);
        std::cerr<<"AVZ2QA coroutine: real condition/receipt/relative wait and six distinct observations\n";
        AvZNext::RequestStop();
    });
    registrationReturned=true;
}
