// Private AMD FSR 3.1.6 real temporal super-resolution, independent of FSR FG.
#pragma once
#include "PvzFsr31Preflight.hpp"
#include "PvzFsr31Lifecycle.hpp"
#include <ffx_upscale.h>
#include "PvzSrExtent.hpp"

struct PvzFsrSr {
    PvzFsr31Api api;
    ffxContext context=nullptr;
    bool ready=false,disabled=false;
    int32_t phaseCount=0;
    uint32_t renderW=800,renderH=480,outputW=1800,outputH=1080;
    PvzFsr31Generator::RealFrameDelta realDelta;
    uint64_t lastFrame=UINT64_MAX,accepted=0;
    bool Init(VkDeviceContext vk,uint32_t width=800,uint32_t height=480,uint32_t outWidth=1800,uint32_t outHeight=1080){
        // The older pinned 800x480 comparison remains available; all adaptive
        // extents are explicitly configured before allocation in the caller.
        if(!(width==800&&height==480&&outWidth==1800&&outHeight==1080)
           && !PvzSrExtent{width,height,outWidth,outHeight}.Valid(8192))return false;
        if(ready)return width==renderW&&height==renderH&&outWidth==outputW&&outHeight==outputH;
        if(disabled||context)return false;
        renderW=width;renderH=height;outputW=outWidth;outputH=outHeight;accepted=0;
        if(!api.LoadAdjacent(L"amd_fidelityfx_upscaler_vk.dll")){disabled=true;return false;}
        uint64_t id=0;std::string name;
        if(!api.QueryExactVersion(vk,FFX_API_CREATE_CONTEXT_DESC_TYPE_UPSCALE,"3.1.6",id,name)){disabled=true;return false;}
        ffxCreateContextDescUpscale create{};
        ffxCreateContextDescUpscaleVersion version{};
        ffxCreateBackendVKDesc backend{};
        ffxOverrideVersion selected{};
        create.header.type=FFX_API_CREATE_CONTEXT_DESC_TYPE_UPSCALE;create.header.pNext=&version.header;
        version.header.type=FFX_API_CREATE_CONTEXT_DESC_TYPE_UPSCALE_VERSION;version.version=FFX_UPSCALER_VERSION;
        version.header.pNext=&backend.header;backend.header.type=FFX_API_CREATE_CONTEXT_DESC_TYPE_BACKEND_VK;backend.deviceContext=vk;
        backend.header.pNext=&selected.header;selected.header.type=FFX_API_DESC_TYPE_OVERRIDE_VERSION;selected.versionId=id;
        // SDR linear color, finite standard depth, pixel-unit low-res motion, real explicit unity exposure.
        create.flags=0;create.maxRenderSize={renderW,renderH};create.maxUpscaleSize={outputW,outputH};
        auto r=api.create(&context,&create.header,nullptr);
        fprintf(stdout,"PVZ_FSR31_SR_CREATE result=%d provider=%s id=%llu\n",(int)r,name.c_str(),(unsigned long long)id);
        if(r!=FFX_API_RETURN_OK||!context){disabled=true;return false;}
        ffxQueryGetProviderVersion selectedActual{};
        selectedActual.header.type=FFX_API_QUERY_DESC_TYPE_GET_PROVIDER_VERSION;
        if(api.query(&context,&selectedActual.header)!=FFX_API_RETURN_OK||selectedActual.versionId!=id){disabled=true;return false;}
        ffxQueryDescUpscaleGetJitterPhaseCount phase{};
        phase.header.type=FFX_API_QUERY_DESC_TYPE_UPSCALE_GETJITTERPHASECOUNT;
        phase.renderWidth=renderW;phase.displayWidth=outputW;phase.pOutPhaseCount=&phaseCount;
        if(api.query(&context,&phase.header)!=FFX_API_RETURN_OK||phaseCount<2||phaseCount>4096){disabled=true;return false;}
        ready=true;
        fprintf(stdout,"PVZ_FSR31_SR_READY exact=3.1.6 render=%ux%u output=%ux%u jitter_phases=%d rcAS=off exposure=1 linear_sdr=1\n",renderW,renderH,outputW,outputH,phaseCount);
        return true;
    }
    bool Jitter(int32_t frame,float* x,float* y){
        if(!ready||!x||!y||frame<0||phaseCount<2)return false;
        ffxQueryDescUpscaleGetJitterOffset j{};j.header.type=FFX_API_QUERY_DESC_TYPE_UPSCALE_GETJITTEROFFSET;
        j.index=frame%phaseCount;j.phaseCount=phaseCount;j.pOutX=x;j.pOutY=y;
        if(api.query(&context,&j.header)!=FFX_API_RETURN_OK)return false;
        return std::isfinite(*x)&&std::isfinite(*y)&&fabsf(*x)<=.5f&&fabsf(*y)<=.5f&&(*x!=0.f||*y!=0.f);
    }
    void Reset(){realDelta.Reset();lastFrame=UINT64_MAX;}
    bool GetDelta(uint64_t frame,bool reset,float& ms){
        if(lastFrame!=UINT64_MAX&&frame!=lastFrame+1)Reset();
        // The first real submitted frame establishes the monotonic interval;
        // a requested reset after prior history begins an independent sequence.
        if(reset&&lastFrame!=UINT64_MAX)Reset();
        return realDelta.Advance(ms);
    }
    bool Execute(uint64_t frame,ffxDispatchDescUpscale& p){
        if(!ready||!p.commandList||!p.color.resource||!p.depth.resource||!p.motionVectors.resource||!p.reactive.resource||!p.exposure.resource||!p.output.resource||
           !std::isfinite(p.frameTimeDelta)||p.frameTimeDelta<=0||p.renderSize.width!=renderW||p.renderSize.height!=renderH||
           p.upscaleSize.width!=outputW||p.upscaleSize.height!=outputH||p.enableSharpening||p.preExposure!=1.f)return false;
        p.header.type=FFX_API_DISPATCH_DESC_TYPE_UPSCALE;
        p.reset=p.reset||lastFrame==UINT64_MAX;
        auto r=api.dispatch(&context,&p.header);
        if(r!=FFX_API_RETURN_OK){fprintf(stderr,"PVZ_FSR31_SR_DISPATCH_FAILED result=%d\n",(int)r);disabled=true;ready=false;return false;}
        lastFrame=frame;auto n=++accepted;
        if(n==1||n%64==0||p.reset)fprintf(stdout,"PVZ_FSR31_SR_EXECUTE_ACCEPTED count=%llu frame=%llu reset=%d rcAS=off input=%ux%u output=%ux%u (not display FPS)\n",
             (unsigned long long)n,(unsigned long long)frame,(int)p.reset,renderW,renderH,outputW,outputH);
        return true;
    }
    bool Destroy(){ready=false;Reset();if(!context)return true;auto r=api.destroy(&context,nullptr);if(r!=FFX_API_RETURN_OK)return false;context=nullptr;return true;}
};
