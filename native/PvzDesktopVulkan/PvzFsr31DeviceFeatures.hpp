#pragma once
#include <cstddef>
#include <cstring>
// Opt-in Vulkan 1.2 queue/proxy prerequisite feature patch; exact SDK provider still queried.
struct PvzFsr31FeaturePatch {
    VkDeviceCreateInfo original{};
    VkPhysicalDeviceFeatures2 localRoot{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2};
    VkPhysicalDeviceTimelineSemaphoreFeatures localTimeline{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_TIMELINE_SEMAPHORE_FEATURES};
    VkPhysicalDeviceShaderFloat16Int8Features localFloat16{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SHADER_FLOAT16_INT8_FEATURES};
    VkPhysicalDeviceFeatures2* root=nullptr;
    VkPhysicalDeviceFeatures priorCore{};
    VkBaseOutStructure* tail=nullptr;
    VkBool32* existingTimeline=nullptr;
    VkBool32 priorTimeline=VK_FALSE;
    VkBool32* existingFloat16=nullptr;VkBool32 priorFloat16=VK_FALSE;bool appended=false;
    bool enabled=false;
    // Vulkan common headers share layout but not C++ aliasing type. Byte copies
    // preserve standards-defined feature chain writes/restores under -O2.
    static VkStructureType Type(const void* p){VkStructureType v;std::memcpy(&v,static_cast<const char*>(p)+offsetof(VkBaseOutStructure,sType),sizeof(v));return v;}
    static VkBaseOutStructure* Next(const void* p){VkBaseOutStructure* v;std::memcpy(&v,static_cast<const char*>(p)+offsetof(VkBaseOutStructure,pNext),sizeof(v));return v;}
    static void SetNext(void* p,VkBaseOutStructure* v){std::memcpy(static_cast<char*>(p)+offsetof(VkBaseOutStructure,pNext),&v,sizeof(v));}

    bool Apply(VkPhysicalDevice physical,VkDeviceCreateInfo& ci,PFN_vkGetPhysicalDeviceFeatures2 getFeatures,PFN_vkGetPhysicalDeviceFormatProperties getFormat,bool wantUpscale=false){
        if(!getFeatures||!getFormat)return false;
        VkPhysicalDeviceTimelineSemaphoreFeatures ts{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_TIMELINE_SEMAPHORE_FEATURES};
        VkPhysicalDeviceShaderFloat16Int8Features fp16{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SHADER_FLOAT16_INT8_FEATURES};
        if(wantUpscale)ts.pNext=&fp16;
        VkPhysicalDeviceFeatures2 supported{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2};supported.pNext=&ts;getFeatures(physical,&supported);
        VkFormatProperties props{};getFormat(physical,VK_FORMAT_R16G16B16A16_UNORM,&props);
        if(!ts.timelineSemaphore||!supported.features.shaderStorageImageExtendedFormats||!(props.optimalTilingFeatures&VK_FORMAT_FEATURE_STORAGE_IMAGE_BIT))return false;
        original=ci;
        if(ci.pNext){auto base=(VkBaseOutStructure*)ci.pNext;if(Type(base)!=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2)return false;root=(VkPhysicalDeviceFeatures2*)base;}
        else{localRoot.features=ci.pEnabledFeatures?*ci.pEnabledFeatures:VkPhysicalDeviceFeatures{};root=&localRoot;}
        priorCore=root->features;
        // Do not append a duplicate timeline struct when XeSS already supplied a Vulkan12 features struct or promoted individual equivalent.
        auto current=(VkBaseOutStructure*)root;
        while(current){
            if(Type(current)==VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES){
                if(existingTimeline||existingFloat16)return false;
                existingTimeline=&((VkPhysicalDeviceVulkan12Features*)current)->timelineSemaphore;
                existingFloat16=&((VkPhysicalDeviceVulkan12Features*)current)->shaderFloat16;
            }
            if(Type(current)==VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_TIMELINE_SEMAPHORE_FEATURES){if(existingTimeline)return false;existingTimeline=&((VkPhysicalDeviceTimelineSemaphoreFeatures*)current)->timelineSemaphore;}
            if(Type(current)==VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SHADER_FLOAT16_INT8_FEATURES){
                if(existingFloat16)return false;existingFloat16=&((VkPhysicalDeviceShaderFloat16Int8Features*)current)->shaderFloat16;
            }
            tail=current;current=Next(current);
        }
        VkBaseOutStructure* appendTail=tail;
        if(existingTimeline){priorTimeline=*existingTimeline;*existingTimeline=VK_TRUE;}
        else{localTimeline.timelineSemaphore=VK_TRUE;SetNext(appendTail,(VkBaseOutStructure*)&localTimeline);appendTail=(VkBaseOutStructure*)&localTimeline;appended=true;}
        if(wantUpscale&&fp16.shaderFloat16){
            if(existingFloat16){priorFloat16=*existingFloat16;*existingFloat16=VK_TRUE;}
            else{localFloat16.shaderFloat16=VK_TRUE;SetNext(appendTail,(VkBaseOutStructure*)&localFloat16);appended=true;}
        } else if(existingFloat16) priorFloat16=*existingFloat16;
        root->features.shaderStorageImageExtendedFormats=VK_TRUE;
        // Typed storage-image load is the required format capability. Other core features only enable where present.
        root->features.shaderStorageImageReadWithoutFormat=supported.features.shaderStorageImageReadWithoutFormat;
        root->features.shaderStorageImageWriteWithoutFormat=supported.features.shaderStorageImageWriteWithoutFormat;
        ci.pEnabledFeatures=nullptr;ci.pNext=root;enabled=true;return true;
    }
    void Restore(VkDeviceCreateInfo& ci){if(!enabled)return;root->features=priorCore;if(existingTimeline)*existingTimeline=priorTimeline;if(existingFloat16)*existingFloat16=priorFloat16;if(appended&&tail)SetNext(tail,nullptr);ci=original;enabled=false;}
};
