#pragma once
#include <cstdint>
// Device-local private QA extent; refuse oversized or inconsistent raster dimensions.
struct PvzSrExtent {
    uint32_t iw=800,ih=480,ow=1800,oh=1080;
    bool operator==(const PvzSrExtent& e)const{return iw==e.iw&&ih==e.ih&&ow==e.ow&&oh==e.oh;}
    // Odd physical extents are fine: only the centered SDK rectangle is even
    // and aspect-correct, while native black margins may be asymmetric by one pixel.
    bool FitsSurface(uint32_t actualWidth,uint32_t actualHeight)const {
        return actualWidth>0&&actualHeight>0&&ow<=actualWidth&&oh<=actualHeight;
    }
    bool Valid(uint32_t limit)const {
        if(iw<160||ih<96||ow<320||oh<192||iw>limit||ih>limit||ow>limit||oh>limit||ow>8192||oh>8192)return false;
        // Exactly 50% dimensions, no anisotropic rescale; original 5:3 (or bounded 16:9) aspect only.
        return uint64_t(iw)*2==ow&&uint64_t(ih)*2==oh &&
           uint64_t(ow)*3>=uint64_t(oh)*5 && uint64_t(ow)*9<=uint64_t(oh)*16;
    }
};
