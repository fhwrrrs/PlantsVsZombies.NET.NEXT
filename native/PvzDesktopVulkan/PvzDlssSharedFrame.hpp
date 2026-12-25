#pragma once
#include <cstdint>

namespace pvzdlss {
// SDK common constants belong to one frame-token/viewport, not to individual
// effects. No second slSetConstants call is allowed after any attempt for that
// frame. Store only values that determine all fields in view(), no raw struct
// padding / pointer equality of a temporary SDK structure.
struct CommonFrameMeta {
    uint32_t frame,iw,ih,ow,oh;
    uintptr_t token;
    float jitterX,jitterY;
    bool reset;
    bool operator==(const CommonFrameMeta& b) const {
        return frame==b.frame && iw==b.iw && ih==b.ih && ow==b.ow && oh==b.oh &&
            token==b.token && jitterX==b.jitterX && jitterY==b.jitterY && reset==b.reset;
    }
};
struct ResourceStamp {
    uintptr_t object=0;
    uint64_t writes=0;
    bool operator==(const ResourceStamp& b) const {return object==b.object&&writes==b.writes;}
};
enum class CommonResult { Submitted, Reused, Conflict, SdkRejected };
struct SharedCommonFrame {
    CommonFrameMeta meta{};
    bool attempted=false, accepted=false, sr=false, srComplete=false, shared=false, fg=false;
    ResourceStamp motion{},depth{};
    bool Current(uint32_t f) const {return attempted&&meta.frame==f;}
    void ResetSession(){*this={};}
    template<typename Submit> CommonResult BeginSr(const CommonFrameMeta& m,bool sharedPlan,
        ResourceStamp mv,ResourceStamp dp,Submit submit) {
        if(Current(m.frame))return CommonResult::Conflict;
        *this={};meta=m;attempted=true;sr=true;shared=sharedPlan;motion=mv;depth=dp;
        accepted=submit();
        return accepted?CommonResult::Submitted:CommonResult::SdkRejected;
    }
    void FinishSr(uint32_t frame,bool success){if(Current(frame)&&sr) srComplete=accepted&&success;}
    template<typename Submit> CommonResult BeginFg(const CommonFrameMeta& m,ResourceStamp mv,ResourceStamp dp,Submit submit){
        if(Current(m.frame)){
            // The only legal reuse is real SR execution with planned shared
            // current-frame resources and exactly the same common metadata.
            if(!accepted||!sr||!srComplete||!shared||fg||!(meta==m)||!(motion==mv)||!(depth==dp))
                return CommonResult::Conflict;
            fg=true;return CommonResult::Reused;
        }
        *this={};meta=m;attempted=true;fg=true;motion=mv;depth=dp;
        accepted=submit();
        return accepted?CommonResult::Submitted:CommonResult::SdkRejected;
    }
};
struct RejectThrottle {
    int code=0;
    uint32_t repeated=0;
    bool blocked=false;
    // A transient scene/resize/marker condition is not a fatal SDK rejection.
    // Permanent integration failures must stop after 3 consecutive attempts.
    bool Note(int c,bool persistent){
        if(c!=code){code=c;repeated=0;}
        if(repeated!=UINT32_MAX)++repeated;
        if(persistent&&repeated>=3)blocked=true;
        return repeated==1||(persistent&&repeated==3);
    }
    void Success(){code=0;repeated=0;}
    void ResetSession(){*this={};}
};
}
