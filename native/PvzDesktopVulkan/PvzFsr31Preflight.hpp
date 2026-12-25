#pragma once
// Private native FSR 3.1 integration prerequisite. Does not create/replace a swapchain
// or dispatch anything. Only callable after explicit opt-in on actual game VkDevice.
#include <windows.h>
#include <vulkan/vulkan.h>
#include <ffx_api.h>
#include <vk/ffx_api_vk.h>
#include <ffx_framegeneration.h>
#include <vk/ffx_api_framegeneration_vk.h>
#include <array>
#include <vector>
#include <string>
#include <cstring>
#include <cctype>
#include <cstdio>

struct PvzFsr31QueuePlan {
    uint32_t family=UINT32_MAX;
    // roles 0 game, 1 compute, 2 present+transfer, 3 image-acquire
    static constexpr uint32_t roleCount=4;
    std::array<float,roleCount> priorities{1.f,1.f,1.f,1.f};
    bool Select(uint32_t graphicsFamily, const VkQueueFamilyProperties& p,bool win32Present) {
        family=UINT32_MAX;
        const VkQueueFlags required=VK_QUEUE_GRAPHICS_BIT|VK_QUEUE_COMPUTE_BIT|VK_QUEUE_TRANSFER_BIT;
        if(p.queueCount<roleCount || (p.queueFlags&required)!=required || !win32Present)return false;
        family=graphicsFamily;return true;
    }
    bool Bind(VkDevice device,PFN_vkGetDeviceQueue getQueue,std::array<VkQueue,roleCount>& queues) const {
        queues.fill(VK_NULL_HANDLE);
        if(family==UINT32_MAX || !device || !getQueue)return false;
        for(uint32_t i=0;i<roleCount;++i){
            getQueue(device,family,i,&queues[i]);
            if(!queues[i])return false;
            for(uint32_t j=0;j<i;++j)if(queues[j]==queues[i])return false;
        }
        return true;
    }
};

struct PvzFsr31Api {
    HMODULE module=nullptr;
    PfnFfxCreateContext create=nullptr;
    PfnFfxDestroyContext destroy=nullptr;
    PfnFfxConfigure configure=nullptr;
    PfnFfxQuery query=nullptr;
    PfnFfxDispatch dispatch=nullptr;
    PvzFsr31Api()=default;
    PvzFsr31Api(const PvzFsr31Api&)=delete;
    PvzFsr31Api& operator=(const PvzFsr31Api&)=delete;
    ~PvzFsr31Api(){ Close(); }
    void Close(){ if(module)FreeLibrary(module);module=nullptr;create=nullptr;destroy=nullptr;configure=nullptr;query=nullptr;dispatch=nullptr; }
    // Callers must destroy all FFX contexts before unloading. No CWD or arbitrary PATH loading.
    bool LoadAdjacent(const wchar_t* basename=L"amd_fidelityfx_framegeneration_vk.dll"){
        if(module)return true;
        wchar_t path[32768];DWORD n=GetModuleFileNameW(nullptr,path,static_cast<DWORD>(std::size(path)));
        if(!n||n>=std::size(path))return false;
        std::wstring file(path,n);auto pos=file.find_last_of(L"\\/");if(pos==std::wstring::npos)return false;
        file.resize(pos+1);file+=basename;
        module=LoadLibraryExW(file.c_str(),nullptr,LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR|LOAD_LIBRARY_SEARCH_DEFAULT_DIRS);
        if(!module){fprintf(stderr,"PVZ_FSR31_LOAD_ERROR win32=%lu (official FidelityFX DLL or dependency)\n",(unsigned long)GetLastError());return false;}
        create=reinterpret_cast<PfnFfxCreateContext>(GetProcAddress(module,"ffxCreateContext"));
        destroy=reinterpret_cast<PfnFfxDestroyContext>(GetProcAddress(module,"ffxDestroyContext"));
        configure=reinterpret_cast<PfnFfxConfigure>(GetProcAddress(module,"ffxConfigure"));
        query=reinterpret_cast<PfnFfxQuery>(GetProcAddress(module,"ffxQuery"));
        dispatch=reinterpret_cast<PfnFfxDispatch>(GetProcAddress(module,"ffxDispatch"));
        if(!create||!destroy||!configure||!query||!dispatch){Close();return false;}
        ffxConfigureDescGlobalDebug debug{};
        debug.header.type=FFX_API_CONFIGURE_DESC_TYPE_GLOBALDEBUG;
        debug.effectId=0;debug.fpMessage=DebugMessage;
        debug.debugLevel=FFX_API_CONFIGURE_GLOBALDEBUG_LEVEL_WARNINGS;
        fprintf(stderr,"PVZ_FSR31_GLOBAL_DEBUG result=%u\n",(unsigned)configure(nullptr,&debug.header));
        return true;
    }
    static void DebugMessage(uint32_t type,const wchar_t* message){
        fprintf(stderr,"PVZ_FSR31_VENDOR_MESSAGE type=%u %ls\n",(unsigned)type,message?message:L"(null)");
        fflush(stderr);
    }
    // Do not guess an SDK version ID, silently accept FSR4 or match a substring of 13.1.7.
    static bool ExactVersionToken(const char* name,const char* version){
        if(!name||!version)return false;
        size_t n=std::strlen(version);
        for(const char* p=name;(p=std::strstr(p,version))!=nullptr;++p){
            auto numeric=[](char c){return std::isdigit(static_cast<unsigned char>(c))||c=='.';};
            if((p==name||!numeric(p[-1]))&&!numeric(p[n]))return true;
        }
        return false;
    }
    bool QueryExactVersion(VkDeviceContext& vk,uint64_t effectDesc,const char* version,uint64_t& id,std::string& name,uint64_t requiredId=0){
        id=0;name.clear();if(!query||!vk.vkDevice||!vk.vkPhysicalDevice||!vk.vkDeviceProcAddr)return false;
        uint64_t count=0;
        ffxQueryDescGetVersions d{};d.header.type=FFX_API_QUERY_DESC_TYPE_GET_VERSIONS;
        d.createDescType=effectDesc;
        d.device=&vk;d.outputCount=&count;
        auto r=query(nullptr,&d.header);
        fprintf(stderr,"PVZ_FSR31_PROVIDER_COUNT type=0x%llx result=%u count=%llu\n",(unsigned long long)effectDesc,(unsigned)r,(unsigned long long)count);
        if(r!=FFX_API_RETURN_OK||!count||count>256)return false;
        std::vector<uint64_t> ids(count);std::vector<const char*> names(count,nullptr);
        d.versionIds=ids.data();d.versionNames=names.data();
        r=query(nullptr,&d.header);
        if(r!=FFX_API_RETURN_OK||count>ids.size()){fprintf(stderr,"PVZ_FSR31_PROVIDER_LIST_FAILED result=%u\n",(unsigned)r);return false;}
        for(uint64_t i=0;i<count;++i){
            fprintf(stderr,"PVZ_FSR31_PROVIDER_ENTRY type=0x%llx id=0x%llx version=%s\n",(unsigned long long)effectDesc,(unsigned long long)ids[i],names[i]?names[i]:"(null)");
            if(ids[i]&&(!requiredId||ids[i]==requiredId)&&ExactVersionToken(names[i],version)){
                id=ids[i];name=names[i];return true;
            }
        }
        return false;
    }
};
