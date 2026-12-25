#pragma once
#include <cstdint>
namespace pvzdlss {
// Conservative SR output limit retained: maximum 3840x2160, exactly 2x.
// Real swapchain may be larger or asymmetrically shaped; do not stretch it.
constexpr bool validExtent(int iw,int ih,int ow,int oh){
 return iw>=320&&iw<=1920&&ih>=192&&ih<=1080
     &&ow==2*iw&&oh==2*ih&&3*iw>=5*ih&&9*iw<=16*ih;
}
struct ImageExtent { uint32_t w=0,h=0; };
struct FgExtent {
    int surfaceWidth=0,surfaceHeight=0;
    int x=0,y=0,boardWidth=0,boardHeight=0;
    int motionWidth=0,motionHeight=0;
    constexpr bool Valid() const {
        return validExtent(motionWidth,motionHeight,boardWidth,boardHeight)&&
            surfaceWidth>=boardWidth&&surfaceHeight>=boardHeight&&
            x==(surfaceWidth-boardWidth)/2&&y==(surfaceHeight-boardHeight)/2;
    }
    constexpr bool MeetsMinimum(uint32_t min) const {
        // Guide §17: minimum applies to backbuffer. For a final-color subrect,
        // also conservatively test the actual generated dimensions.
        return Valid()&&uint32_t(surfaceWidth)>=min&&uint32_t(surfaceHeight)>=min&&
            uint32_t(boardWidth)>=min&&uint32_t(boardHeight)>=min;
    }
    constexpr bool MatchesPlanes(ImageExtent hudless,ImageExtent ui,ImageExtent motion,ImageExtent depth) const {
        return Valid()&&hudless.w==uint32_t(surfaceWidth)&&hudless.h==uint32_t(surfaceHeight)&&
            ui.w==hudless.w&&ui.h==hudless.h&&motion.w==uint32_t(motionWidth)&&motion.h==uint32_t(motionHeight)&&
            depth.w==motion.w&&depth.h==motion.h;
    }
    constexpr bool operator==(const FgExtent& b) const {
        return surfaceWidth==b.surfaceWidth&&surfaceHeight==b.surfaceHeight&&
          x==b.x&&y==b.y&&boardWidth==b.boardWidth&&boardHeight==b.boardHeight&&
          motionWidth==b.motionWidth&&motionHeight==b.motionHeight;
    }
};
constexpr FgExtent centeredFgExtent(int sw,int sh,int iw,int ih,int ow,int oh){
    if(!validExtent(iw,ih,ow,oh)||sw<ow||sh<oh)return {};
    return {sw,sh,(sw-ow)/2,(sh-oh)/2,ow,oh,iw,ih};
}
constexpr bool validFgExtent(int sw,int sh,int x,int y,int w,int h,int iw,int ih,
 int ow,int oh){
    auto expected=centeredFgExtent(sw,sh,iw,ih,ow,oh);
    return expected.Valid()&&x==expected.x&&y==expected.y&&w==ow&&h==oh;
}
}
