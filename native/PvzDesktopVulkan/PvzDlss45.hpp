// Private NVIDIA Streamline SR and optional FG integration; no OTA.
#pragma once
#include <sl.h>
#include "PvzDlssSharedFrame.hpp"
#include "PvzDlssExtentPolicy.hpp"
#include "PvzDlssWsiRecovery.hpp"
#include "PvzDlssRetentionPolicy.hpp"
#include <sl_dlss.h>
#include <sl_dlss_g.h>
#include <sl_reflex.h>
#include <sl_pcl.h>
#include <atomic>
#include <sl_security.h>
#include <cwchar>
#include <string>
#include <cstdlib>
#include <cmath>
namespace pvzdlss {
static uint32_t renderWidth=900,renderHeight=540,outputWidth=1800,outputHeight=1080;
static bool filePresent(const std::wstring& file){DWORD attrs=GetFileAttributesW(file.c_str());return attrs!=INVALID_FILE_ATTRIBUTES&&!(attrs&FILE_ATTRIBUTE_DIRECTORY);}
static bool fgRequested(){return true;}
static bool fgProxy=false,fgReady=false,fgOn=false,fgFault=false,fgGlobalTagsLive=false;
static SharedCommonFrame sharedCommon;
static RejectThrottle fgRejects;
static CallbackMailbox fgApiError;
static WsiRecovery fgWsiRecovery;
static FgRetentionPolicy fgLifetime;
static sl::FrameToken* cachedFrameToken=nullptr;
static uint32_t cachedFrameNumber=UINT32_MAX;
static void clearFrameSession(){
    sharedCommon.ResetSession();fgRejects.ResetSession();fgWsiRecovery.ResetSession();fgLifetime.ResetSession();fgApiError.Take();
    cachedFrameToken=nullptr;cachedFrameNumber=UINT32_MAX;fgGlobalTagsLive=false;
}
static FgExtent activeFgExtent{};
static uint32_t fgMin=0,fgPrepared=UINT32_MAX,fgPresented=UINT32_MAX,fgStatus=0,fgNoConfirmedPair=0;
static bool fgSimulationStart=false,fgSimulationEnd=false,fgSimMarkersOK=false;
static void onFgError(const sl::APIError& e){fgApiError.Note(int(e.vkRes));}
static HMODULE mod=nullptr;
static bool enabled=false, started=false, srEligible=false, fgEligible=false, fgFeaturesLoaded=false;
static bool srExtentRejected=false;
static PFN_vkAcquireNextImageKHR rawAcquire=nullptr;
static bool nativeAcquireReady(VkDevice device,PFN_vkAcquireNextImageKHR proxyAcquire){
 // SR only: the previous RTX run showed no acquire hook loaded by DLSS/common/PCL.
 // Keep the SL presentation hooks (common's required before/after present) and obtain
 // the missing robust acquisition dispatch directly from the system Vulkan loader.
 auto loader=GetModuleHandleW(L"vulkan-1.dll");
 if(!loader)loader=LoadLibraryExW(L"vulkan-1.dll",nullptr,LOAD_LIBRARY_SEARCH_SYSTEM32);
 auto get=loader?reinterpret_cast<PFN_vkGetDeviceProcAddr>(GetProcAddress(loader,"vkGetDeviceProcAddr")):nullptr;
 rawAcquire=get?reinterpret_cast<PFN_vkAcquireNextImageKHR>(get(device,"vkAcquireNextImageKHR")):nullptr;
 fprintf(stderr,"PVZ_DLSS45_WSI_NATIVE_ACQUIRE available=%d distinct_from_SL=%d actual_route=%s\n",rawAcquire!=nullptr,rawAcquire&&rawAcquire!=proxyAcquire,fgProxy?"SL_FG_proxy":"native_loader");
 return rawAcquire!=nullptr;
}
[[noreturn]] static void wsiFatal(const char* stage,VkResult r,uint32_t index=UINT32_MAX,uint32_t count=0){
 fprintf(stderr,"PVZ_DLSS45_WSI_FATAL stage=%s result=%d hex=0x%08x image=%u count=%u (SR not claimed; exiting safely)\n",stage,int(r),uint32_t(r),index,count);
 fflush(stderr);fflush(stdout);
 ExitProcess(42);
}

static std::wstring directory;
static PFun_slInit* init=nullptr;
static PFun_slSetFeatureLoaded* setFeatureLoaded=nullptr;
static PFun_slDLSSGGetState* fgGetState=nullptr;
static PFun_slDLSSGSetOptions* fgSetOptions=nullptr;
static PFun_slReflexGetState* reflexGetState=nullptr;
static PFun_slReflexSetOptions* reflexSetOptions=nullptr;
static PFun_slReflexSleep* reflexSleep=nullptr;
static PFun_slPCLSetMarker* pclMarker=nullptr;
static PFun_slPCLSetOptions* pclSetOptions=nullptr;
static PFun_slShutdown* shutdown=nullptr;
static PFun_slIsFeatureSupported* supported=nullptr;
static PFun_slGetFeatureRequirements* requirements=nullptr;
static PFun_slGetFeatureVersion* version=nullptr;
static PFun_slGetFeatureFunction* getFeature=nullptr;
static PFun_slGetNewFrameToken* token=nullptr;
static PFun_slSetConstants* constants=nullptr;
static PFun_slSetTagForFrame* tags=nullptr;
static PFun_slEvaluateFeature* evaluate=nullptr;
static PFun_slFreeResources* freeResources=nullptr;
static PFun_slDLSSSetOptions* options=nullptr;
static PFun_slDLSSGetOptimalSettings* settings=nullptr;
static bool requested() {return true;}
static void log(sl::LogType,const char* text){ if(text) fprintf(stderr,"PVZ_DLSS45_SL %s\n",text); }
static bool good(sl::Result r,const char* stage) {if(r==sl::Result::eOk)return true;fprintf(stderr,"PVZ_DLSS45_ERROR stage=%s result=%d\n",stage,int(r));return false;}
static void disableFg();
static void stop(){disableFg();if(started&&shutdown){good(shutdown(),"shutdown");started=false;}enabled=false;fgProxy=false;fgReady=false;fgFault=false;srEligible=false;fgEligible=false;fgFeaturesLoaded=false;clearFrameSession();}
static PFN_vkGetInstanceProcAddr start(){
 if(!requested())return nullptr;
 clearFrameSession();
 wchar_t path[32768]={};DWORD n=GetModuleFileNameW(nullptr,path,32768);
 if(!n||n>=32768)return nullptr;
 directory.assign(path,n);size_t sep=directory.find_last_of(L"\\/"); if(sep==std::wstring::npos)return nullptr; directory.resize(sep);
 directory+=L"\\DLSS45";
 auto file=directory+L"\\sl.interposer.dll";
 if(!sl::security::verifyEmbeddedSignature(file.c_str())){fprintf(stderr,"PVZ_DLSS45_ERROR untrusted interposer\n");return nullptr;}
 mod=LoadLibraryExW(file.c_str(),nullptr,LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR|LOAD_LIBRARY_SEARCH_DEFAULT_DIRS);if(!mod)return nullptr;
 #define LOAD(dst,name) dst=reinterpret_cast<decltype(dst)>(GetProcAddress(mod,name));if(!dst)return nullptr
 LOAD(init,"slInit");LOAD(setFeatureLoaded,"slSetFeatureLoaded");LOAD(shutdown,"slShutdown");LOAD(supported,"slIsFeatureSupported");LOAD(requirements,"slGetFeatureRequirements");LOAD(version,"slGetFeatureVersion");LOAD(getFeature,"slGetFeatureFunction");LOAD(token,"slGetNewFrameToken");LOAD(constants,"slSetConstants");LOAD(tags,"slSetTagForFrame");LOAD(evaluate,"slEvaluateFeature");LOAD(freeResources,"slFreeResources");
 #undef LOAD
 auto gipa=reinterpret_cast<PFN_vkGetInstanceProcAddr>(GetProcAddress(mod,"vkGetInstanceProcAddr"));if(!gipa)return nullptr;
 const wchar_t* paths[]={directory.c_str()};
 sl::Feature features[]={sl::kFeatureDLSS,sl::kFeatureDLSS_G,sl::kFeatureReflex,sl::kFeaturePCL};
 sl::Preferences prefs{};prefs.renderAPI=sl::RenderAPI::eVulkan;
 prefs.flags=sl::PreferenceFlags::eDisableCLStateTracking|sl::PreferenceFlags::eUseFrameBasedResourceTagging;
 // Do not request optional FG plugins that are not installed.
 fgFeaturesLoaded=fgRequested()&&filePresent(directory+L"\\sl.dlss_g.dll")&&filePresent(directory+L"\\sl.reflex.dll")&&filePresent(directory+L"\\sl.pcl.dll");
 prefs.featuresToLoad=features;prefs.numFeaturesToLoad=fgFeaturesLoaded?4:1;prefs.pathsToPlugins=paths;prefs.numPathsToPlugins=1;
 prefs.engine=sl::EngineType::eCustom;prefs.engineVersion="MonoGame-3.8.6.1-PvZ-NEXT";prefs.projectId="6b103664-dc7d-4d99-a07b-178d00bd7412";prefs.logMessageCallback=log;
 if(!good(init(prefs,sl::kSDKVersion),"slInit")){
    if(!fgFeaturesLoaded)return nullptr;
    // Initialization can fail solely because the optional FG plugin is unavailable.
    good(shutdown(),"optional FG startup cleanup");fgFeaturesLoaded=false;prefs.numFeaturesToLoad=1;
    if(!good(init(prefs,sl::kSDKVersion),"slInit SR only"))return nullptr;
 }
 started=true;
 sl::FeatureRequirements req{};sl::FeatureVersion ver{};
 srEligible=good(requirements(sl::kFeatureDLSS,req),"feature requirements")&&good(version(sl::kFeatureDLSS,ver),"feature version")&&bool(req.flags&sl::FeatureRequirementFlags::eVulkanSupported);
 fprintf(stderr,"PVZ_DLSS45_PREFLIGHT SL=%u.%u.%u NGX=%u.%u.%u driver=%u.%u.%u required=%u.%u.%u app_OTA=off driver_DRS_unmodified\n",ver.versionSL.major,ver.versionSL.minor,ver.versionSL.build,ver.versionNGX.major,ver.versionNGX.minor,ver.versionNGX.build,req.driverVersionDetected.major,req.driverVersionDetected.minor,req.driverVersionDetected.build,req.driverVersionRequired.major,req.driverVersionRequired.minor,req.driverVersionRequired.build);
 if(!(ver.versionNGX==sl::Version(310,9,16))){fprintf(stderr,"PVZ_DLSS45_ERROR exact NGX version required\n");srEligible=false;}
 if(!srEligible&&!good(setFeatureLoaded(sl::kFeatureDLSS,false),"disable unqualified SR")){stop();return nullptr;}
 if(fgFeaturesLoaded){
  sl::FeatureRequirements fgr{};
  if(good(requirements(sl::kFeatureDLSS_G,fgr),"FG requirements")&&(fgr.flags&sl::FeatureRequirementFlags::eVulkanSupported)){
    fgProxy=true;fgEligible=true;
    fprintf(stderr,"PVZ_DLSSG_PREFLIGHT Vulkan supported; real proxy required for acquisition/presentation\n");
  }else {
    for(auto feature:{sl::kFeatureDLSS_G,sl::kFeatureReflex,sl::kFeaturePCL})
        if(!good(setFeatureLoaded(feature,false),"unload unavailable FG companion")){stop();return nullptr;}
  }
 }
 if(!srEligible&&!fgEligible){stop();return nullptr;}
 enabled=true;return gipa;
}
static bool isSupported(VkPhysicalDevice physical){if(!enabled||!srEligible)return false;sl::AdapterInfo adapter{};adapter.vkPhysicalDevice=physical;return good(supported(sl::kFeatureDLSS,adapter),"selected Vulkan adapter");}
static bool setup(VkPhysicalDevice physical){
 srExtentRejected=false;
 if(!isSupported(physical))return false;
 if(!good(getFeature(sl::kFeatureDLSS,"slDLSSGetOptimalSettings",reinterpret_cast<void*&>(settings)),"load settings")||!settings||
 !good(getFeature(sl::kFeatureDLSS,"slDLSSSetOptions",reinterpret_cast<void*&>(options)),"load options")||!options)return false;
 sl::DLSSOptions opt{};opt.mode=sl::DLSSMode::eMaxPerformance;opt.performancePreset=sl::DLSSPreset::ePresetM;opt.outputWidth=outputWidth;opt.outputHeight=outputHeight;
 // Linear half-float scene; NVIDIA's SDK requires HDR processing mode for linear colors, even for SDR display.
 opt.colorBuffersHDR=sl::Boolean::eTrue;opt.useAutoExposure=sl::Boolean::eTrue;opt.alphaUpscalingEnabled=sl::Boolean::eFalse;
 sl::DLSSOptimalSettings result{}; if(!good(settings(opt,result),"DLSS optimal settings"))return false;
 fprintf(stderr,"PVZ_DLSS45_RANGE preset_requested=M(%u) opt=%ux%u min=%ux%u max=%ux%u input=%ux%u out=%ux%u\n",(unsigned)opt.performancePreset,result.optimalRenderWidth,result.optimalRenderHeight,result.renderWidthMin,result.renderHeightMin,result.renderWidthMax,result.renderHeightMax,renderWidth,renderHeight,outputWidth,outputHeight);
 if(result.renderWidthMin>renderWidth||result.renderHeightMin>renderHeight||result.renderWidthMax<renderWidth||result.renderHeightMax<renderHeight){fprintf(stderr,"PVZ_DLSS45_ERROR identical comparison input unsupported\n");srExtentRejected=true;return false;}
 fprintf(stderr,"PVZ_DLSS45_MODEL_STATUS requested=M(13) driver overrides possible, unchanged; do not infer internal model from API acceptance\n");
 return good(options(sl::ViewportHandle(0),opt),"set model M options");
}
static sl::float4x4 identity(){sl::float4x4 a{};for(int i=0;i<4;i++){a[i]={0,0,0,0};(&a[i].x)[i]=1;}return a;}
static sl::Constants view(float jx,float jy,bool reset){
 sl::Constants c{};
 // Stable depth replay uses an equivalent fixed virtual perspective camera (near=1, far=100, aspect=800/480, tan(fovY/2)=.5).
 float sx=2.f*float(renderHeight)/float(renderWidth),sy=2.f,a=-100.f/99.f,b=-100.f/99.f;
 c.cameraViewToClip[0]={sx,0,0,0}; c.cameraViewToClip[1]={0,sy,0,0}; c.cameraViewToClip[2]={0,0,a,-1}; c.cameraViewToClip[3]={0,0,b,0};
 c.clipToCameraView[0]={1/sx,0,0,0}; c.clipToCameraView[1]={0,1/sy,0,0}; c.clipToCameraView[2]={0,0,0,1/b}; c.clipToCameraView[3]={0,0,-1,a/b};
 c.clipToPrevClip=identity();c.prevClipToClip=identity();c.clipToLensClip=identity();
 c.jitterOffset={jx,jy};c.mvecScale={1.f/renderWidth,1.f/renderHeight};c.cameraPinholeOffset={0,0};
 c.cameraPos={0,0,0};c.cameraUp={0,1,0};c.cameraRight={1,0,0};c.cameraFwd={0,0,-1};
 c.cameraNear=1.f;c.cameraFar=100.f;c.cameraFOV=2.f*atanf(.5f);c.cameraAspectRatio=float(renderWidth)/float(renderHeight);
 c.depthInverted=sl::Boolean::eFalse;c.cameraMotionIncluded=sl::Boolean::eTrue;c.motionVectors3D=sl::Boolean::eFalse;c.reset=reset?sl::Boolean::eTrue:sl::Boolean::eFalse;
 c.motionVectorsDilated=sl::Boolean::eFalse;c.motionVectorsJittered=sl::Boolean::eFalse;
 c.orthographicProjection=sl::Boolean::eFalse; // equivalent stable virtual perspective depth; no world/camera logic change
 return c;
}

// Exactly one native runtime owns Vulkan WSI. An unavailable plugin is unloaded
// before swapchain creation; never bypass FG's acquire hook after ownership.
static bool setupFg(VkPhysicalDevice physical){
 if(!fgProxy)return false;
 sl::AdapterInfo a{};a.vkPhysicalDevice=physical;
 if(!good(supported(sl::kFeatureDLSS_G,a),"FG selected adapter")||
    !good(supported(sl::kFeatureReflex,a),"FG Reflex adapter")||
    !good(supported(sl::kFeaturePCL,a),"FG PCL adapter")){
  return false; // caller disables the complete FG hook family before WSI creation
 }
 #define FG_FN(member,feature,name) if(!good(getFeature(feature,name,reinterpret_cast<void*&>(member)),name)||!member)return false
 FG_FN(fgGetState,sl::kFeatureDLSS_G,"slDLSSGGetState");
 FG_FN(fgSetOptions,sl::kFeatureDLSS_G,"slDLSSGSetOptions");
 FG_FN(reflexGetState,sl::kFeatureReflex,"slReflexGetState");
 FG_FN(reflexSetOptions,sl::kFeatureReflex,"slReflexSetOptions");
 FG_FN(reflexSleep,sl::kFeatureReflex,"slReflexSleep");
 FG_FN(pclMarker,sl::kFeaturePCL,"slPCLSetMarker");
 FG_FN(pclSetOptions,sl::kFeaturePCL,"slPCLSetOptions");
 #undef FG_FN
 sl::ReflexState rs{};sl::ReflexOptions ro{};ro.mode=sl::ReflexMode::eLowLatency;
 sl::PCLOptions po{};
 if(!good(reflexGetState(rs),"Reflex state")||!rs.lowLatencyAvailable||
    !good(reflexSetOptions(ro),"Reflex low latency")||!good(pclSetOptions(po),"PCL options"))return false;
 sl::DLSSGOptions off{};off.mode=sl::DLSSGMode::eOff;off.onErrorCallback=onFgError;
 if(!good(fgSetOptions(sl::ViewportHandle(0),off),"FG initial OFF"))return false;
 fgMin=0;activeFgExtent={};fgReady=true;fprintf(stderr,"PVZ_DLSSG_PROXY_READY Reflex/PCL initialized, OFF (not generated)\n");return true;
}
static sl::FrameToken* frameToken(uint32_t f){
 if(cachedFrameNumber!=f||!cachedFrameToken){
    cachedFrameToken=nullptr;
    if(!good(token(cachedFrameToken,&f),"frame token")||!cachedFrameToken)return nullptr;
    cachedFrameNumber=f;
 }
 return cachedFrameToken;
}
static CommonFrameMeta meta(uint32_t frame,sl::FrameToken* ft,float jx,float jy,bool reset){
 return {frame,renderWidth,renderHeight,outputWidth,outputHeight,reinterpret_cast<uintptr_t>(ft),jx,jy,reset};
}
static bool marker(uint32_t frame,sl::PCLMarker m){
 if(!fgReady)return false;
 auto ft=frameToken(frame);return ft&&good(pclMarker(m,*ft),"PCL marker");
}
static void beginFgFrame(uint32_t frame){
 if(!fgReady)return;
 fgSimulationStart=false;fgSimulationEnd=false;fgSimMarkersOK=false;
 // Called at start of actual Update; sleep there, rather than in Present.
}
static bool setFgOff(bool temporary=false){
 if(!fgReady)return true;
 if(!fgOn){fgStatus=0;fgPrepared=UINT32_MAX;fgNoConfirmedPair=0;activeFgExtent={};return true;}
 sl::DLSSGOptions off{};off.mode=sl::DLSSGMode::eOff;off.onErrorCallback=onFgError;
 const bool keep=fgLifetime.OffRetainFlag(temporary);
 if(keep)off.flags=sl::DLSSGFlags::eRetainResourcesWhenOff;
 if(!good(fgSetOptions(sl::ViewportHandle(0),off),temporary?"FG transient suspend":"FG OFF"))return false;
 fgLifetime.OffAccepted(keep,activeFgExtent);
 fgOn=false;fgStatus=0;fgPrepared=UINT32_MAX;fgNoConfirmedPair=0;activeFgExtent={};
 fprintf(stderr,"PVZ_DLSSG_OFF native frames only retained=%d temporary=%d\n",fgLifetime.retainedAllocation,temporary);return true;
}
static void disableFg(){if(!setFgOff())wsiFatal("FG disable failed",VK_ERROR_INITIALIZATION_FAILED);}
enum class FgPreflight { Ready, SizeNotSupported, SdkRejected };
static FgPreflight fgStateBefore(const FgExtent& ext,const sl::DLSSGOptions& opts){
 sl::DLSSGState state{};
 if(!fgReady||fgFault||!good(fgGetState(sl::ViewportHandle(0),state,&opts),"FG state preflight"))return FgPreflight::SdkRejected;
 fgMin=state.minWidthOrHeight;
 if(!ext.MeetsMinimum(fgMin)){
    fprintf(stderr,"PVZ_DLSSG_EXTENT_UNSUPPORTED surface=%dx%d rect=%d,%d,%dx%d sdk_min=%u\n",ext.surfaceWidth,ext.surfaceHeight,ext.x,ext.y,ext.boardWidth,ext.boardHeight,fgMin);
    return FgPreflight::SizeNotSupported;
 }
 return state.numFramesToGenerateMax>=1?FgPreflight::Ready:FgPreflight::SdkRejected;
}
static bool enableFg(const sl::DLSSGOptions& opts,const FgExtent& ext){
 if(fgOn)return activeFgExtent==ext;
 if(!fgLifetime.CompatibleResume(ext))return false;
 if(!good(fgSetOptions(sl::ViewportHandle(0),opts),"FG set 2x"))return false;
 activeFgExtent=ext;fgOn=true;fgStatus=1;fgNoConfirmedPair=0;
 fprintf(stderr,"PVZ_DLSSG_REQUEST official 1 generated per real frame; surface=%dx%d rect=%d,%d,%dx%d mvec_depth=%dx%d output unverified retained_resume=%d\n",
    ext.surfaceWidth,ext.surfaceHeight,ext.x,ext.y,ext.boardWidth,ext.boardHeight,ext.motionWidth,ext.motionHeight,fgLifetime.retainedAllocation);
 return true;
}
// Clear errors at EVERY WSI boundary, including native-only/SR-only frames.
// The SL interposer may report the last-known WSI result rather than the
// individual API call result. Never carry an OFF-frame callback to FG enable.
static bool handleWsiOutcome(uint32_t frame,int mainResult,CallbackBatch callback,bool stateOk,const char* boundary){
    const auto decision=ClassifyWsi(mainResult,callback,stateOk);
    if(callback.result!=WsiOk||mainResult==WsiOutOfDate||!stateOk)
        fprintf(stderr,"PVZ_DLSSG_WSI_EVENT boundary=%s frame=%u main_vk=%d callback_vk=%d callback_outdated=%d fg_on=%d state_ok=%d recreate=%d\n",
            boundary,frame,mainResult,callback.result,callback.outOfDate,fgOn,stateOk,decision.recreate);
    if(decision.recreate){
        fgWsiRecovery.Outdated(frame,fgOn);
        if(fgWsiRecovery.blocked)fgFault=true;
        disableFg(); // retire before destroying any swapchain resources.
        fprintf(stderr,"PVZ_DLSSG_WSI_RECOVERY frame=%u attempt=%u pending=%d blocked=%d; retire/recreate before next acquisition\n",
            frame,fgWsiRecovery.attempts,fgWsiRecovery.pending,fgFault);
    }
    if(decision.fgFault){
        fgFault=true;disableFg();
        fprintf(stderr,"PVZ_DLSSG_WSI_FATAL_FG frame=%u state_ok=%d callback_vk=%d; FG stopped, ordinary path independent\n",frame,stateOk,callback.result);
    }
    return decision.recreate;
}
// The old proxy has now been destroyed after waiting for GPU completion. An
// out-of-date callback emitted by THAT retired proxy is already handled by
// this recreation, and must not be carried into the replacement generation.
static void retireWsiCallback(){
    const auto callback=fgApiError.Take();
    if(callback.result==WsiOk)return;
    fprintf(stderr,"PVZ_DLSSG_WSI_RETIRED_CALLBACK callback_vk=%d callback_outdated=%d old_proxy_retired=true\n",callback.result,callback.outOfDate);
    if(!IsWsiSoft(callback.result)){fgFault=true;disableFg();}
}
static bool inspectFgPresent(uint32_t f,int mainResult){
    const bool submitted=fgOn&&fgPrepared==f;
    sl::DLSSGState st{};
    bool stateOk=true;
    if(submitted)stateOk=good(fgGetState(sl::ViewportHandle(0),st,nullptr),"FG state after present")&&st.status==sl::DLSSGStatus::eOk;
    const auto api=fgApiError.Take(); // important even if not submitted!
    if(!stateOk)fprintf(stderr,"PVZ_DLSSG_REJECT state=%u callback_vk=%d\n",uint32_t(st.status),api.result);
    const bool recreate=handleWsiOutcome(f,mainResult,api,stateOk,"present");
    if(recreate||fgFault||!submitted)return recreate;
    fgPresented=f;
    if(fgStatus<2&&st.numFramesActuallyPresented>=2)
        fprintf(stderr,"PVZ_DLSSG_SDK_PRESENT_COUNT count=%u frame=%u (SDK count, not independent displayed-FPS measurement)\n",st.numFramesActuallyPresented,f);
    fgStatus=st.numFramesActuallyPresented>=2?2:1;
    if(st.numFramesActuallyPresented>=2){fgNoConfirmedPair=0;fgWsiRecovery.ConfirmPair();}
    else if(++fgNoConfirmedPair>=16){
        fprintf(stderr,"PVZ_DLSSG_NO_CONFIRMED_PAIR 16 prepared real frames, SDK never confirms two presents; FG stopped; SR independent\n");
        fgFault=true;disableFg();
    }
    return false;
}
}
