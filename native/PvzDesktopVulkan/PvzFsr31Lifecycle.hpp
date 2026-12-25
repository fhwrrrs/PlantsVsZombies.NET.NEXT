#pragma once
// Private official FSR3.1 Vulkan lifecycle, not dispatched until actual scene gate passes.
#include "PvzFsr31Preflight.hpp"
#include "PvzFsrFgExtent.hpp"
#include <cmath>
#include <chrono>
#include <atomic>
#include <cstdio>

struct PvzFsr31Proxy {
    enum class Result { Ready, Unsupported, Poisoned };
    PvzFsr31Api api;
    ffxContext context=nullptr;
    VkSwapchainKHR handle=VK_NULL_HANDLE;
    VkDevice device=VK_NULL_HANDLE;
    ffxCreateContextDescFrameGenerationSwapChainVK createDesc{};
    ffxCreateContextDescFrameGenerationSwapChainVersionVK apiVersion{};
    ffxOverrideVersion overrideVersion{};
    ffxQueryDescSwapchainReplacementFunctionsVK funcs{};
    // Exact bundled provider IDs from the pinned SDK 2.4.0 source. These constants
    // constrain enumeration; the actual override is always its returned ID.
    static constexpr uint64_t BundledProxyId=0xF65D564B00000000ull | FFX_FRAMEGENERATION_SWAPCHAIN_VK_MAKE_VERSION(3,1,7);
    static constexpr uint64_t BundledFgId=0xF600000000000000ull | FFX_FRAMEGENERATION_SWAPCHAIN_VK_MAKE_VERSION(3,1,6);
    bool accepted=false;
    bool Ready()const{return accepted&&context&&handle&&funcs.pOutGetSwapchainImagesKHR&&funcs.pOutAcquireNextImageKHR&&funcs.pOutQueuePresentKHR&&funcs.pOutDestroySwapchainFFXAPI;}
    static bool ExactPinnedProxyVersionResult(ffxReturnCode_t result,const ffxQueryGetProviderVersion& query,uint64_t requested){
        if(result==FFX_API_RETURN_OK)return query.versionId==requested;
        // Pinned SDK 2.4.0 fsr3/vk/ffx_provider_framegenerationswapchain_vk.cpp
        // returns ERROR_PARAMETER (6) for GET_PROVIDER_VERSION; global fallback
        // ffx_query_fallback.cpp handles only UNKNOWN_DESCTYPE (2). The source's
        // GetProvider override lookup selects only the explicitly enumerated ID.
        // This known query defect is not an ownership failure: callers have a
        // successfully created context, proxy handle and complete replacement table.
        return result==FFX_API_RETURN_ERROR_PARAMETER && requested==BundledProxyId &&
               query.versionId==0 && query.versionName==nullptr;
    }
    uint64_t IssuedPresents()const{return Ready()&&funcs.pOutGetLastPresentCountFFXAPI?funcs.pOutGetLastPresentCountFFXAPI(handle):UINT64_MAX;}
    // Must be called outside game queue mutex and after old native swapchain/view teardown.
    // On Poisoned state the engine must stop, never pass the possibly proxy handle to ordinary Vulkan.
    Result Create(VkDeviceContext& vk,const VkSwapchainCreateInfoKHR& info,const std::array<VkQueue,4>& queues,uint32_t family,
                  PFN_vkQueueSubmitFFXAPI gameSubmit,uint64_t& fgId){
        if(context||handle){fprintf(stderr,"PVZ_FSR31_PROXY_PRECONDITION residual context=%d handle=%d\n",!!context,!!handle);return Result::Poisoned;}
        if(!gameSubmit||!vk.vkDevice||!vk.vkPhysicalDevice||!vk.vkDeviceProcAddr){
            fprintf(stderr,"PVZ_FSR31_PROXY_PRECONDITION missing submit or device; native fallback\n");return Result::Unsupported;
        }
        accepted=false;
        for(unsigned i=0;i<4;i++){if(!queues[i])return Result::Unsupported;for(unsigned j=0;j<i;j++)if(queues[i]==queues[j])return Result::Unsupported;}
        if(info.oldSwapchain!=VK_NULL_HANDLE||!api.LoadAdjacent())return Result::Unsupported;
        uint64_t proxyId=0;std::string fgName,proxyName;
        if(!api.QueryExactVersion(vk,FFX_API_CREATE_CONTEXT_DESC_TYPE_FRAMEGENERATION,"3.1.6",fgId,fgName,BundledFgId)||
           !api.QueryExactVersion(vk,FFX_API_CREATE_CONTEXT_DESC_TYPE_FGSWAPCHAIN_VK,"3.1.7",proxyId,proxyName,BundledProxyId))return Result::Unsupported;
        fprintf(stderr,"PVZ_FSR31_PROVIDER_SELECTION FG=%s id=0x%llx proxy=%s id=0x%llx\n",fgName.c_str(),(unsigned long long)fgId,proxyName.c_str(),(unsigned long long)proxyId);
        device=vk.vkDevice;
        createDesc={};apiVersion={};overrideVersion={};funcs={};
        createDesc.header.type=FFX_API_CREATE_CONTEXT_DESC_TYPE_FGSWAPCHAIN_VK;
        createDesc.header.pNext=&apiVersion.header;
        apiVersion.header.type=FFX_API_CREATE_CONTEXT_DESC_TYPE_FRAMEGENERATIONSWAPCHAIN_VERSION_VK;
        apiVersion.version=FFX_FRAMEGENERATION_SWAPCHAIN_VK_VERSION;
        apiVersion.header.pNext=&overrideVersion.header;
        overrideVersion.header.type=FFX_API_DESC_TYPE_OVERRIDE_VERSION;overrideVersion.versionId=proxyId;
        createDesc.physicalDevice=vk.vkPhysicalDevice;createDesc.device=device;createDesc.swapchain=&handle;createDesc.createInfo=info;
        // One application queue with external synchronization callback; three dedicated SDK queues.
        createDesc.gameQueue={queues[0],family,gameSubmit};createDesc.asyncComputeQueue={queues[1],family,nullptr};
        createDesc.presentQueue={queues[2],family,nullptr};createDesc.imageAcquireQueue={queues[3],family,nullptr};
        // Persistent descriptors and handle member: pointers remain live throughout context lifetime.
        fprintf(stderr,"PVZ_FSR31_PROXY_CREATE_BEGIN extent=%ux%u format=%d usage=0x%x minImages=%u presentMode=%d family=%u\n",
                info.imageExtent.width,info.imageExtent.height,(int)info.imageFormat,(unsigned)info.imageUsage,info.minImageCount,(int)info.presentMode,family);
        fflush(stderr);
        auto r=api.create(&context,&createDesc.header,nullptr);
        fprintf(stderr,"PVZ_FSR31_PROXY_CREATE_RETURN result=%u context=%d handle=%d\n",(unsigned)r,!!context,!!handle);
        if(r!=FFX_API_RETURN_OK){if(context||handle)return Result::Poisoned;device=VK_NULL_HANDLE;return Result::Unsupported;}
        if(!context||!handle)return Result::Poisoned; // success with missing output is never ordinary Vulkan ownership
        funcs.header.type=FFX_API_QUERY_DESC_TYPE_FGSWAPCHAIN_FUNCTIONS_VK;
        auto tableResult=api.query(&context,&funcs.header);
        fprintf(stderr,"PVZ_FSR31_PROXY_TABLE result=%u get=%d acquire=%d present=%d destroy=%d\n",(unsigned)tableResult,
                !!funcs.pOutGetSwapchainImagesKHR,!!funcs.pOutAcquireNextImageKHR,!!funcs.pOutQueuePresentKHR,!!funcs.pOutDestroySwapchainFFXAPI);
        if(tableResult!=FFX_API_RETURN_OK)return Result::Poisoned; // failed query: don't trust partially initialized function pointers
        if(!funcs.pOutGetSwapchainImagesKHR||!funcs.pOutAcquireNextImageKHR||!funcs.pOutQueuePresentKHR||!funcs.pOutDestroySwapchainFFXAPI)
            return RollbackBeforeViews("incomplete replacement table");
        ffxQueryGetProviderVersion selected{};selected.header.type=FFX_API_QUERY_DESC_TYPE_GET_PROVIDER_VERSION;
        auto versionResult=api.query(&context,&selected.header);
        fprintf(stderr,"PVZ_FSR31_PROXY_VERSION_QUERY result=%u selected=0x%llx name=%s requested=0x%llx\n",
                (unsigned)versionResult,(unsigned long long)selected.versionId,selected.versionName?selected.versionName:"(null)",(unsigned long long)proxyId);
        if(!ExactPinnedProxyVersionResult(versionResult,selected,proxyId))return RollbackBeforeViews("unexpected provider version");
        if(versionResult==FFX_API_RETURN_ERROR_PARAMETER)
            fprintf(stderr,"PVZ_FSR31_PROXY_VERSION_QUERY_KNOWN_317_LIMITATION exact bundled override selected; independent version query unsupported by pinned SDK\n");
        accepted=true;
        return Result::Ready;
    }
    // Create succeeded but the new proxy cannot be used. No engine views,
    // acquired images or GPU presents exist yet. Only a successfully queried
    // replacement destruction function may retire this handle; never raw Vulkan.
    Result RollbackBeforeViews(const char* reason){
        fprintf(stderr,"PVZ_FSR31_PROXY_ROLLBACK reason=%s\n",reason);
        if(!funcs.pOutDestroySwapchainFFXAPI||!context||!handle)return Result::Poisoned;
        if(!DestroyAfterViews())return Result::Poisoned;
        fprintf(stderr,"PVZ_FSR31_PROXY_ROLLBACK_COMPLETE ordinary swapchain permitted\n");
        return Result::Unsupported;
    }
    VkResult GetImages(uint32_t* count,VkImage* images){return Ready()?funcs.pOutGetSwapchainImagesKHR(device,handle,count,images):VK_ERROR_INITIALIZATION_FAILED;}
    VkResult Acquire(uint64_t timeout,VkSemaphore sem,VkFence fence,uint32_t* index){return Ready()?funcs.pOutAcquireNextImageKHR(device,handle,timeout,sem,fence,index):VK_ERROR_INITIALIZATION_FAILED;}
    VkResult Present(VkQueue main,const VkPresentInfoKHR& info){return Ready()?funcs.pOutQueuePresentKHR(main,&info):VK_ERROR_INITIALIZATION_FAILED;}
    bool RegisterUI(const FfxApiResource* ui){
        if(!Ready())return false;ffxConfigureDescFrameGenerationSwapChainRegisterUiResourceVK desc{};
        desc.header.type=FFX_API_CONFIGURE_DESC_TYPE_FGSWAPCHAIN_REGISTERUIRESOURCE_VK;
        if(ui){desc.uiResource=*ui;desc.flags=FFX_FRAMEGENERATION_UI_COMPOSITION_FLAG_USE_PREMUL_ALPHA|FFX_FRAMEGENERATION_UI_COMPOSITION_FLAG_ENABLE_INTERNAL_UI_DOUBLE_BUFFERING;}
        return api.configure(&context,&desc.header)==FFX_API_RETURN_OK;
    }
    // Stop new frame submissions before calling; this dispatch must not run under game queue lock.
    bool Wait(){if(!context)return true;ffxDispatchDescFrameGenerationSwapChainWaitForPresentsVK d{};d.header.type=FFX_API_DISPATCH_DESC_TYPE_FGSWAPCHAIN_WAIT_FOR_PRESENTS_VK;return api.dispatch(&context,&d.header)==FFX_API_RETURN_OK;}
    // Call AFTER Wait, device idle, game-created image views/framebuffers released, generator context destroyed.
    bool DestroyAfterViews(){
        if(!context&&!handle)return true;
        if(!funcs.pOutDestroySwapchainFFXAPI||!context||!handle)return false;
        if(api.destroy(&context,nullptr)!=FFX_API_RETURN_OK)return false;
        context=nullptr;auto old=handle;handle=VK_NULL_HANDLE;
        funcs.pOutDestroySwapchainFFXAPI(device,old,nullptr,(void*)old);funcs={};device=VK_NULL_HANDLE;accepted=false;
        return true;
    }
};

struct PvzFsr31Generator {
    PvzFsr31Proxy* proxy=nullptr;ffxContext context=nullptr;
    ffxCreateContextDescFrameGeneration createDesc{};
    ffxCreateContextDescFrameGenerationVersion version{};
    ffxCreateBackendVKDesc backend{};
    ffxOverrideVersion selected{};
    ffxCreateContextDescFrameGenerationHudless hudless{};
    std::atomic<bool> configured{false};
    bool ready=false,disabled=false;
    std::atomic<uint64_t> preparedFrame{0};
    std::atomic<bool> PrepareReady{false};
    std::atomic<bool> PreparedReset{true};
    std::atomic<uint64_t> successfulCallbacks{0};
    FfxApiRect2D preparedRect{};
    FfxApiDimensions2D displaySize{};
    FfxApiDimensions2D renderSize{};
    bool Matches(FfxApiDimensions2D display,FfxApiDimensions2D render,uint32_t backFormat) const {
        return context && ready && displaySize.width==display.width && displaySize.height==display.height &&
            renderSize.width==render.width && renderSize.height==render.height && createDesc.backBufferFormat==backFormat;
    }
    static ffxReturnCode_t Generate(ffxDispatchDescFrameGeneration* desc,void* user){
        auto self=static_cast<PvzFsr31Generator*>(user);
        if(!self||!self->ready||!self->configured||!self->PrepareReady||!desc||!self->proxy||!self->proxy->api.dispatch||!self->context||
           desc->frameID!=self->preparedFrame||desc->numGeneratedFrames!=1||!desc->commandList||!desc->presentColor.resource||!desc->outputs[0].resource||
           desc->presentColor.description.width!=self->displaySize.width||desc->presentColor.description.height!=self->displaySize.height||
           desc->outputs[0].description.width!=self->displaySize.width||desc->outputs[0].description.height!=self->displaySize.height||
           desc->generationRect.left!=self->preparedRect.left||desc->generationRect.top!=self->preparedRect.top||
           desc->generationRect.width!=self->preparedRect.width||desc->generationRect.height!=self->preparedRect.height){
            // The official swapchain checks numGeneratedFrames after the callback even on failure.
            // Explicitly suppress any uninitialized interpolation destination.
            if(desc)desc->numGeneratedFrames=0;
            fprintf(stderr,"PVZ_FSR31_CALLBACK_REJECTED no valid matched Prepare; generated=0\n");
            return FFX_API_RETURN_ERROR_PARAMETER;
        }
        const bool reset=desc->reset||self->PreparedReset.load();
        auto result=self->proxy->api.dispatch(&self->context,&desc->header);
        if(result==FFX_API_RETURN_OK&&desc->numGeneratedFrames==1){
            if(reset)fprintf(stdout,"PVZ_FSR31_CALLBACK_RESET accepted warmup frame=%llu; not counted as distinct generated frame\n",(unsigned long long)desc->frameID);
            else {auto n=++self->successfulCallbacks;if(n==1||n%64==0)
                fprintf(stdout,"PVZ_FSR31_CALLBACK_ACCEPTED count=%llu frame=%llu num_generated_requested=1 reset=0 (not actual display feedback)\n",
                  (unsigned long long)n,(unsigned long long)desc->frameID);}
        }else {
            desc->numGeneratedFrames=0;
            fprintf(stderr,"PVZ_FSR31_CALLBACK_FAILED result=%d; generated=0\n",(int)result);
            if(result==FFX_API_RETURN_OK)result=FFX_API_RETURN_ERROR_PARAMETER;
        }
        return result;
    }
    bool Create(PvzFsr31Proxy& p,VkDeviceContext vk,uint64_t id,FfxApiDimensions2D output,FfxApiDimensions2D render,uint32_t backFormat,uint32_t hudlessFormat,bool preflightOnly=false){
        if((!preflightOnly&&!p.Ready())||id!=PvzFsr31Proxy::BundledFgId||context||disabled)return false;
        ready=false;
        proxy=&p;createDesc={};version={};backend={};selected={};hudless={};
        createDesc.header.type=FFX_API_CREATE_CONTEXT_DESC_TYPE_FRAMEGENERATION;
        createDesc.header.pNext=&version.header;version.header.type=FFX_API_CREATE_CONTEXT_DESC_TYPE_FRAMEGENERATION_VERSION;
        version.version=FFX_FRAMEGENERATION_VERSION;version.header.pNext=&backend.header;
        backend.header.type=FFX_API_CREATE_CONTEXT_DESC_TYPE_BACKEND_VK;backend.deviceContext=vk;backend.header.pNext=&selected.header;
        selected.header.type=FFX_API_DESC_TYPE_OVERRIDE_VERSION;selected.versionId=id;
        if(hudlessFormat!=FFX_API_SURFACE_FORMAT_UNKNOWN){selected.header.pNext=&hudless.header;hudless.header.type=FFX_API_CREATE_CONTEXT_DESC_TYPE_FRAMEGENERATION_HUDLESS;hudless.hudlessBackBufferFormat=hudlessFormat;}
        if(!PvzFsrFgExtent{output.width,output.height,render.width,render.height}.ValidDimensions(8192))return false;
        displaySize=output;renderSize=render;createDesc.displaySize=output;createDesc.maxRenderSize=render;createDesc.backBufferFormat=backFormat;
        // First implementation intentionally synchronous. No invented camera-motion flags, HDR or display-resolution vectors.
        auto r=p.api.create(&context,&createDesc.header,nullptr);
        fprintf(stderr,"PVZ_FSR31_GENERATOR_CREATE result=%d ctx=%d\n",(int)r,!!context);
        if(r==FFX_API_RETURN_OK&&context){
            ffxQueryGetProviderVersion actual{};actual.header.type=FFX_API_QUERY_DESC_TYPE_GET_PROVIDER_VERSION;
            auto qr=p.api.query(&context,&actual.header);
            fprintf(stderr,"PVZ_FSR31_GENERATOR_VERSION result=%d selected=0x%llx requested=0x%llx\n",(int)qr,(unsigned long long)actual.versionId,(unsigned long long)id);
            if(qr==FFX_API_RETURN_OK&&actual.versionId==id){ready=true;return true;}
        }
        // Never retain a partially validated context as a reusable FG context.
        // No commands were dispatched or UI registered; if the SDK refuses destruction,
        // preserve the foreign context for controlled teardown and fail closed.
        disabled=true;
        if(context&&p.api.destroy(&context,nullptr)==FFX_API_RETURN_OK)context=nullptr;
        return false;
    }
    bool Configure(bool enabled,uint64_t realFrame,FfxApiRect2D rect,const FfxApiResource* color,const FfxApiResource* ui){
        if(!proxy||!context||(enabled&&!ready))return false;
        if(!enabled&&!ready)return true; // never configured or registered
        if(enabled){
            PvzFsrFgExtent geom{displaySize.width,displaySize.height,renderSize.width,renderSize.height,
                rect.left,rect.top,rect.width,rect.height};
            if(!geom.ValidDimensions(8192)||!geom.ValidRect()||
                !ui||!ui->resource||ui->description.width!=displaySize.width||ui->description.height!=displaySize.height||
                (color&&(!color->resource||color->description.width!=displaySize.width||color->description.height!=displaySize.height)))return false;
        }
        PrepareReady=false;
        // The input layer may be a HUDless backbuffer; current UI registered separately for actual and generated presents.
        if(enabled&&!proxy->RegisterUI(ui))return false;
        ffxConfigureDescFrameGeneration cfg{};cfg.header.type=FFX_API_CONFIGURE_DESC_TYPE_FRAMEGENERATION;
        cfg.swapChain=(void*)proxy->handle;cfg.frameGenerationEnabled=enabled;cfg.frameGenerationCallback=enabled?Generate:nullptr;
        cfg.frameGenerationCallbackUserContext=this;cfg.allowAsyncWorkloads=false;cfg.onlyPresentGenerated=false;
        cfg.generationRect=rect;cfg.frameID=realFrame;if(enabled&&color)cfg.HUDLessColor=*color;
        if(proxy->api.configure(&context,&cfg.header)!=FFX_API_RETURN_OK)return false;
        preparedRect=rect;preparedFrame=realFrame;configured=enabled;
        // Disabled configure flushes referenced generation resources; unregister UI only after it returns.
        if(!enabled&&!proxy->RegisterUI(nullptr))return false;
        return true;
    }
    // Caller must provide actual jittered depth/motion, known camera projection and correct resource barriers.
    // No substituting zero vectors, synthetic fixed time, or invented world camera data.
    bool Prepare(ffxDispatchDescFrameGenerationPrepareV2& desc){
        if(!ready||!proxy||!context||!configured||desc.frameID!=preparedFrame||!desc.commandList||!desc.depth.resource||!desc.motionVectors.resource||
           !std::isfinite(desc.frameTimeDelta)||desc.frameTimeDelta<=0||
           desc.renderSize.width!=renderSize.width||desc.renderSize.height!=renderSize.height||
           desc.depth.description.width!=renderSize.width||desc.depth.description.height!=renderSize.height||
           desc.motionVectors.description.width!=renderSize.width||desc.motionVectors.description.height!=renderSize.height||
           !std::isfinite(desc.jitterOffset.x)||!std::isfinite(desc.jitterOffset.y)||fabsf(desc.jitterOffset.x)>.5f||fabsf(desc.jitterOffset.y)>.5f||
           desc.motionVectorScale.x!=1.f||desc.motionVectorScale.y!=1.f||
           !std::isfinite(desc.cameraNear)||!std::isfinite(desc.cameraFar)||desc.cameraNear<=0||desc.cameraFar<=desc.cameraNear||
           !std::isfinite(desc.cameraFovAngleVertical)||desc.cameraFovAngleVertical<=0)return false;
        desc.header.type=FFX_API_DISPATCH_DESC_TYPE_FRAMEGENERATION_PREPARE_V2;
        // Ordered after Configure and before proxy Present/callback.
        PreparedReset=desc.reset;
        PrepareReady=proxy->api.dispatch(&context,&desc.header)==FFX_API_RETURN_OK;
        return PrepareReady;
    }
    // No app performance measurements: SDK algorithm input only, real submitted frame cadence.
    struct RealFrameDelta {
        std::chrono::steady_clock::time_point previous{};bool havePrevious=false;
        void Reset(){havePrevious=false;}
        bool Advance(float& elapsedMs){auto now=std::chrono::steady_clock::now();if(!havePrevious){previous=now;havePrevious=true;return false;}
            elapsedMs=std::chrono::duration<float,std::milli>(now-previous).count();previous=now;return std::isfinite(elapsedMs)&&elapsedMs>0;}
    };
    bool DestroyAfterWait(){if(!context){ready=false;return true;}if(configured||!proxy)return false;
        if(proxy->api.destroy(&context,nullptr)!=FFX_API_RETURN_OK)return false;context=nullptr;proxy=nullptr;PrepareReady=false;ready=false;return true;}
};
