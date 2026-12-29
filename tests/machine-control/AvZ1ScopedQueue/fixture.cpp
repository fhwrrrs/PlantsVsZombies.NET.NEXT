#define PVZNEXT_LEGACY_SCOPED_QUEUE_PORT
#include "legacy_runtime.h"
#include <cassert>
#include <cstdlib>
using namespace AvZ;
namespace {
std::string mode(){const char* m=std::getenv("PVZ_QA_QUEUE_MODE");return m?m:"normal";}
template<class F> void reject(F&& f){
    bool caught=false;try{f();}catch(const std::exception&){caught=true;}
    assert(caught);
}
int chain=0;
}
void AScript(){
    const auto m=mode();
    if(m=="no-hooks"){SetTime(0,1);return;}
    if(m=="native")SelectCards({ASUNFLOWER,APEASHOOTER,APUFF_SHROOM,AWALL_NUT,APUMPKIN,ALILY_PAD,ASQUASH,ACOFFEE_BEAN,AM_ICE_SHROOM});
    assert(NowTime(1)==Port::ScopedQueue::unknownTime);
    reject([]{InsertGuard g(false);});
    SetTime(-65535,1);
    reject([]{Card(SUNFLOWER,1,1);});
    reject([]{Delay(1);});
    SetTime(-201,2);
    reject([]{InsertOperation([]{});});
    if(m=="limit"){
        SetTime(0,1);
        for(std::size_t i=0;i<Port::ScopedQueue::maxOperations;++i)InsertOperation([]{});
        reject([]{InsertOperation([]{});});
        AvZNext::RequestStop();
        return;
    }
    if(m=="miss"){
        SetTime(-1,1);Card(SUNFLOWER,1,1);
        return;
    }
    if(m=="depart"){
        SetTime(4,1);Card(SUNFLOWER,1,1);
        return;
    }
    if(m=="cross"){
        SetTime(-751,10);reject([]{InsertOperation([]{});});
        InsertTimeOperation(-200,2,[]{
            assert(NowTime(2)==-200&&chain==0);SetNowTime();
            assert(Port::cursor&&Port::cursor->wave==2&&Port::cursor->time==-200);
            Delay(200);InsertOperation([]{assert(NowTime(2)==0&&chain==1);++chain;});
            ++chain;
        });
        InsertTimeOperation(-750,10,[]{
            assert(NowTime(10)==-750&&chain==2);SetNowTime();
            assert(Port::cursor&&Port::cursor->wave==10&&Port::cursor->time==-750);
            std::fputs("SCOPED_QUEUE_CROSS_OK\n",stderr);AvZNext::RequestStop();
        });
        return;
    }
    if(m=="unknown-anchor"){
        InsertTimeOperation(-1,2,[]{Card(SUNFLOWER,1,1);});
        return;
    }
    if(m=="budget"){
        SetTime(0,1);
        for(unsigned i=0;i<Port::ScopedQueue::maxCallbacksPerTick+1;++i)
            InsertOperation([]{});
        return;
    }
    SetTime(-1,1);Card(SUNFLOWER,1,1);
    InsertTimeOperation(0,1,[]{
        assert(NowTime(1)==0&&chain==0);
        // Isolated original-style queued callback, not ambient registration cursor.
        reject([]{Card(SUNFLOWER,1,3);});
        SetTime({0,1});
        Card(APEASHOOTER,1,2);
        // Immediate nested operation restores its parent's insertion cursor.
        InsertOperation([]{
            SetTime(2,1);Card(PUFF_SHROOM,1,1);
            ++chain;
        });
        assert(Port::cursor&&Port::cursor->time==0&&chain==1);
        {
            InsertGuard noInsert(false);
            reject([]{SetTime(4,1);});
            Shovel(1,1);
            // Exception unwinding restores nested direct/queued scope.
            try{InsertGuard nested(true);throw std::runtime_error("test");}catch(const std::runtime_error&){}
            assert(!Port::ScopedQueue::inserted);
        }
        assert(Port::ScopedQueue::inserted);
        SetTime(-1,1);reject([]{Card(SUNFLOWER,1,4);});
        SetNowTime();
        assert(Port::cursor&&Port::cursor->wave==1&&Port::cursor->time==0);
        Delay(2);
        InsertOperation([]{
            assert(NowTime(1)==2&&chain==2);
            chain=3;
        });
        ++chain;
    });
    // Registered before the callback's tick-2 insertions.
    InsertTimeOperation(2,1,[]{assert(chain==2);});
    // A foreign ATick/AConnect callback cannot silently borrow a registration
    // cursor, but its explicitly guarded direct operation is supported.
    AConnect(ATime(1,1),[]{
        reject([]{SetTime(9,1);});
        reject([]{InsertOperation([]{});});
        {InsertGuard direct(false);InsertOperation([]{assert(NowTime(1)==1);});}
        assert(Port::ScopedQueue::inserted);
    });
    InsertTimeOperation(4,1,[]{Card(SUNFLOWER,1,4);assert(false&&"cancelled operation ran");});
    InsertTimeOperation(3,1,[]{
        assert(chain==3);
        if(mode()=="native"){
            assert(!AGetPlantPtr(1,1,ASUNFLOWER));
            assert(AGetPlantPtr(1,2,APEASHOOTER));
            assert(AGetPlantPtr(1,1,APUFF_SHROOM));
            assert(!AGetPlantPtr(1,4,ASUNFLOWER));
        }
        std::fputs("SCOPED_QUEUE_OK\n",stderr);
        AvZNext::RequestStop();
    });
}
AOnExitFight(if(mode()=="depart"){
    assert(Port::ScopedQueue::queue.empty()&&Port::ScopedQueue::cancelled==1);
    std::fputs("SCOPED_QUEUE_DEPART_OK\n",stderr);
})
