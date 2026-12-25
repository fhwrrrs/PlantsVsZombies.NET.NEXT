#pragma once
#include "PvzSrExtent.hpp"
#include <cstdint>

// FG display/input/active-color geometry from AMD's API:
// https://gpuopen.com/manuals/fsr_sdk/techniques/frame-interpolation-api/
// Full presentation color is displaySize; generationRect is exactly the
// composited upscaler output, with its top-left mapped to depth/motion texel 0.
// Physical dimensions may be odd; the actual game output retains exact aspect.
struct PvzFsrFgExtent {
    uint32_t displayW=0,displayH=0,renderW=0,renderH=0;
    int32_t x=0,y=0,w=0,h=0;
    bool ValidDimensions(uint32_t limit)const {
        return limit>0 && displayW>=320&&displayH>=192&&displayW<=limit&&displayH<=limit&&
            displayW<=8192&&displayH<=8192&&renderW>=160&&renderH>=96&&
            renderW<=displayW&&renderH<=displayH;
    }
    bool ValidRect()const {
        if(x<0||y<0||w<=0||h<=0||uint32_t(w)>displayW||uint32_t(h)>displayH)return false;
        // No overflow-prone addition: compare against available margins.
        return uint32_t(x)==(displayW-uint32_t(w))/2 &&
            uint32_t(y)==(displayH-uint32_t(h))/2 &&
            uint64_t(uint32_t(w))*renderH==uint64_t(uint32_t(h))*renderW;
    }
    bool ValidAdaptive(const PvzSrExtent& expected,uint32_t limit)const {
        return ValidDimensions(limit)&&ValidRect()&&expected.Valid(limit)&&expected.FitsSurface(displayW,displayH)&&
            expected.iw==renderW&&expected.ih==renderH&&expected.ow==uint32_t(w)&&expected.oh==uint32_t(h);
    }
    bool ValidLegacy(uint32_t limit) const {
        return ValidDimensions(limit)&&ValidRect()&&displayW==1920&&displayH==1080&&renderW==800&&renderH==480&&w==1800&&h==1080;
    }
};
