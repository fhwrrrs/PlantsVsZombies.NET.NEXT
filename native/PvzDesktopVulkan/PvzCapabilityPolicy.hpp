#pragma once
#include <cstdint>
#include "PvzHybridOwnerEpoch.hpp"

namespace pvzcaps {
enum Feature : uint32_t { DlssSR=1, FsrSR=2, XessSR=4, DlssFG=8, FsrFG=16 };
// A standard owner is required even for SR-only installations: it does not
// require any frame-generation swapchain queue, Streamline or other vendor.
constexpr bool NeedsOwnerState(bool streamlineStarted,bool fsrQueues,uint32_t verified){
    return streamlineStarted||fsrQueues||verified!=0;
}
constexpr int PublicOwner(pvzhybrid::Owner owner){
    return owner==pvzhybrid::Owner::Dlss?1:owner==pvzhybrid::Owner::Raw?2:owner==pvzhybrid::Owner::Fsr?3:-1;
}
constexpr pvzhybrid::Owner InternalOwner(int owner){
    return owner==1?pvzhybrid::Owner::Dlss:owner==2?pvzhybrid::Owner::Raw:owner==3?pvzhybrid::Owner::Fsr:pvzhybrid::Owner::None;
}
constexpr bool AllowsOwner(int owner,uint32_t verified,bool fsrQueues){
    return owner==2||(owner==1&&bool(verified&(DlssSR|DlssFG)))||(owner==3&&fsrQueues&&bool(verified&FsrFG));
}
// This mask is computed from successful SDK/device/context probes and observed
// runtime rejection. It is never an estimate of actual presented/generated FPS.
constexpr uint32_t VisibleMask(uint32_t verified,bool fsrSrFault,bool xessFault,bool dlssFgFault,bool fsrFgFault){
    return verified&~((fsrSrFault?FsrSR:0u)|(xessFault?XessSR:0u)|(dlssFgFault?DlssFG:0u)|(fsrFgFault?FsrFG:0u));
}
}
