#pragma once
#include <cstdint>
// Main-thread WSI state machine. Renderer must stop acquisition before Drain,
// prove every old image view released before Detach, and install no live owner
// until successful first acquire. Failure after destructive transition is fatal.
namespace pvzhybrid {
enum class Owner : uint8_t { None, Raw, Dlss, Fsr };
enum class Phase : uint8_t { Empty, Live, Draining, Detaching, Creating, Acquiring, Poisoned };
struct Ticket { Owner owner; uint64_t epoch; };
struct OwnerEpoch {
    Owner live=Owner::None, next=Owner::None;
    Phase phase=Phase::Empty;
    uint64_t epoch=0;
    bool request(Owner target,bool menu,bool available) {
        if(!menu||!available||target==Owner::None||target==live||next!=Owner::None||
            (phase!=Phase::Live&&phase!=Phase::Empty))return false;
        next=target;return true;
    }
    bool beginBoundary(bool frameSubmitted, bool noParallelApplicationCalls) {
        if(next==Owner::None||!frameSubmitted||!noParallelApplicationCalls)return false;
        if(phase==Phase::Empty){phase=Phase::Creating;return true;}
        if(phase!=Phase::Live)return false;
        phase=Phase::Draining;return true;
    }
    bool drain(bool drained) {
        if(phase!=Phase::Draining)return false;
        if(!drained){phase=Phase::Poisoned;return false;}
        phase=Phase::Detaching;return true;
    }
    bool detach(bool allViewsReleased,bool oldOwnerDestroyed) {
        if(phase!=Phase::Detaching)return false;
        if(!allViewsReleased||!oldOwnerDestroyed){phase=Phase::Poisoned;return false;}
        live=Owner::None;phase=Phase::Creating;return true;
    }
    bool created(bool exactOwnerInstalled,bool completeReplacementTable) {
        if(phase!=Phase::Creating)return false;
        if(!exactOwnerInstalled||!completeReplacementTable){phase=Phase::Poisoned;return false;}
        ++epoch;phase=Phase::Acquiring;return true;
    }
    bool acquired(bool firstAcquired) {
        if(phase!=Phase::Acquiring)return false;
        if(!firstAcquired){phase=Phase::Poisoned;return false;}
        live=next;next=Owner::None;phase=Phase::Live;return true;
    }
    bool accepts(Ticket t)const {return phase==Phase::Live&&t.owner==live&&t.epoch==epoch;}
    Ticket ticket()const{return {live,epoch};}
};
}
