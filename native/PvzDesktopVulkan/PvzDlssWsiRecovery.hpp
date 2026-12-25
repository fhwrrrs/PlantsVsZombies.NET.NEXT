#pragma once
#include <cstdint>
#include <atomic>
namespace pvzdlss {
// Vulkan result values, kept standalone for independent policy tests.
constexpr int WsiOk=0, WsiOutOfDate=-1000001004, WsiSuboptimal=1000001003;
constexpr bool IsWsiSoft(int r){return r==WsiOk||r==WsiSuboptimal||r==WsiOutOfDate;}
constexpr int CallbackPriority(int r){return r==WsiOk?0:r==WsiSuboptimal?1:r==WsiOutOfDate?2:3;}
// SL's error callback may run on the internal present thread. Do not block or
// let a later transient message overwrite an already observed severe error.
struct CallbackBatch { int result=WsiOk; bool outOfDate=false; };
struct CallbackMailbox {
    // Preserve both the fatal result and a simultaneous out-of-date notice.
    // This is a lock-free 64-bit atomic on the supported Windows x64 target.
    std::atomic<uint64_t> value{0};
    static constexpr uint64_t outOfDateBit=uint64_t(1)<<32;
    void Note(int r){
        if(r==WsiOk)return;
        uint64_t old=value.load(std::memory_order_relaxed);
        for(;;){
            int prior=int32_t(uint32_t(old));uint64_t next=old;
            if(r==WsiOutOfDate)next|=outOfDateBit;
            if(CallbackPriority(r)>CallbackPriority(prior))
                next=(next&~uint64_t(0xffffffffu))|uint32_t(r);
            if(next==old||value.compare_exchange_weak(old,next,std::memory_order_relaxed))break;
        }
    }
    CallbackBatch Take(){
        uint64_t old=value.exchange(0,std::memory_order_relaxed);
        return {int32_t(uint32_t(old)),(old&outOfDateBit)!=0};
    }
};
constexpr int MergeWsiResult(int mainResult,int actualResult,bool actualAvailable){
    return actualAvailable&&CallbackPriority(actualResult)>CallbackPriority(mainResult)?actualResult:mainResult;
}
struct WsiDecision {
    bool recreate, fgFault;
};
constexpr WsiDecision ClassifyWsi(int mainResult,CallbackBatch callback,bool stateOk){
    return {mainResult==WsiOutOfDate||callback.outOfDate||callback.result==WsiOutOfDate,
            !stateOk||!IsWsiSoft(callback.result)};
}
// Not a permanent FG rejection: a recoverable out-of-date error must retire
// the current proxy and get a new acquired image. Inhibit the first subsequent
// real frame, allowing managed shared history to reset before arming again.
// Repeated faults before a verified generated pair still fail closed.
struct WsiRecovery {
    uint32_t attempts=0,lastFailure=0;
    bool pending=false,acquired=false,blocked=false;
    void Outdated(uint32_t frame,bool fgWasOn){
        if(fgWasOn&&++attempts>2)blocked=true;
        if(fgWasOn||pending){
            pending=true;acquired=false;lastFailure=frame;
        }
    }
    void AcquireVerified(){if(pending)acquired=true;}
    bool CanPrepare(uint32_t frame)const {
        return !blocked&&(!pending||(acquired&&uint32_t(frame-lastFailure)>1));
    }
    void ConfirmPair(){attempts=0;pending=false;acquired=false;}
    void ResetSession(){*this={};}
};
}
