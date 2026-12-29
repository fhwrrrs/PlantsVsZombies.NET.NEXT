// Self-written realtime fog regression. The controller receives no native
// zombie list for this hidden scene, even after the actual first spawn.
#include <avz.h>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <string>

namespace {
bool registrationReturned=false;
std::int64_t requestId=0;
int issued=0, afterAckFrames=0, timeHits=0;

void check_visibility()
{
    assert(registrationReturned);
    assert(AvZNext::Hidden() && AGetMainObject()->EnemiesHidden());
    bool unavailable=false;
    try {
        (void)AAliveFilter<AZombie>([](const AZombie*) {return true;}).Empty();
    } catch (const std::runtime_error& e) {
        unavailable=std::string(e.what())=="zombie observation unavailable in this scene";
    }
    // A hidden list must never be passed off as a known empty battlefield.
    assert(unavailable);
}
}

void AScript()
{
    AConnect(ATime(1,0), [] {
        check_visibility();
        assert(ANowTime(1)==0);
        assert(++timeHits==1);
    });
    AConnect([] {
        check_visibility();
        return requestId==0 && ANowWave()>=1 &&
            AGetMainObject()->Sun()==50 && AIsSeedUsable(APUFF_SHROOM) &&
            AGetPlantIndex(1,4)<0;
    }, [] {
        check_visibility();
        assert(++issued==1);
        ACard(APUFF_SHROOM,1,4);
        requestId=AvZNext::LastRequestId();
        assert(requestId>0);
    });
    AConnect([] {
        check_visibility();
        return requestId!=0;
    }, [] {
        check_visibility();
        const auto* receipt=AvZNext::Ack(requestId);
        if (!receipt) return;
        assert(receipt->result=="planted");
        if (AGetPlantIndex(1,4,APUFF_SHROOM)<0) return;
        assert(ANowWave()>=1 && AGetMainObject()->Sun()==50);
        assert(!AIsSeedUsable(APUFF_SHROOM));
        assert(issued==1);
        if (++afterAckFrames==6)
        {
            assert(AvZNext::Pending()==0);
            // Sampling may hit the exact first-wave anchor or miss it. A
            // timed callback must never be silently replayed after that tick.
            assert(timeHits+AvZNext::MissedTimes()==1);
            std::cerr<<"AVZ2QA fog: hidden filter explicitly unavailable after wave; exact ATime hits "
                     <<timeHits<<"; explicit misses "<<AvZNext::MissedTimes()
                     <<"; six post-ack observations\n";
            AvZNext::RequestStop();
        }
    });
    registrationReturned=true;
}
