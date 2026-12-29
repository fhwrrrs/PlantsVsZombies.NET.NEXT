// Self-written realtime regression. No third-party code or game-process access.
// The disposable PoolSmoke setup contains a visible cob at (1,3), 1500 sun,
// and a normal selected Sunflower. The callback must observe these facts.
#include <avz.h>
#include <cassert>
#include <cstdint>
#include <iostream>

namespace {
bool registrationReturned=false;
std::int64_t requestId=0;
int issued=0, afterAckFrames=0;
int chosenRow=0, chosenCol=0;
constexpr int Candidates[][2]={{1,3},{2,5},{6,4}};
}

void AScript()
{
    AConnect([] {
        // This also catches firing a predicate synchronously during AScript,
        // even if a registration-time default board happened to return false.
        assert(registrationReturned);
        return requestId==0 && AGetMainObject()->Sun()==1500 &&
            AIsSeedUsable(ASUNFLOWER) && AGetPlantIndex(1,3)>=0;
    }, [] {
        assert(registrationReturned);
        assert(++issued==1);
        for (const auto& cell:Candidates)
        {
            if (AGetPlantIndex(cell[0],cell[1])>=0) continue;
            chosenRow=cell[0];chosenCol=cell[1];
            ACard(ASUNFLOWER,chosenRow,chosenCol);
            requestId=AvZNext::LastRequestId();
            assert(requestId>0);
            return;
        }
        assert(false && "fixture should provide an observed free candidate");
    });
    AConnect([] {
        assert(registrationReturned);
        return requestId!=0;
    }, [] {
        const auto* receipt=AvZNext::Ack(requestId);
        if (!receipt) return;
        assert(receipt->result=="planted");
        // The ack and next public observation can be separated by sampling;
        // do not claim a local pointer is an engine result.
        if (AGetPlantIndex(chosenRow,chosenCol,ASUNFLOWER)<0) return;
        assert(chosenRow==2 && chosenCol==5); // first candidate was occupied
        assert(AGetMainObject()->Sun()==1450);
        assert(!AIsSeedUsable(ASUNFLOWER));
        assert(issued==1);
        if (++afterAckFrames==6)
        {
            assert(AvZNext::Pending()==0);
            std::cerr<<"AVZ2QA day: conditional action and six post-ack observations\n";
            AvZNext::RequestStop();
        }
    });
    registrationReturned=true;
}
