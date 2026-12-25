#pragma once
#include <vulkan/vulkan.h>
// Only UNORM byte-to-byte conversion, exactly same extent, no scaling/interpolation.
// A nearest blit drops G/B/A and retains the actual R channel; no readback or made-up mask.
inline bool PvzFsrSrMaskFormatFeatures(VkFormatFeatureFlags source,VkFormatFeatureFlags dest){
    const VkFormatFeatureFlags src=VK_FORMAT_FEATURE_BLIT_SRC_BIT|VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT|VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BLEND_BIT;
    const VkFormatFeatureFlags dst=VK_FORMAT_FEATURE_BLIT_DST_BIT|VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT;
    return (source&src)==src&&(dest&dst)==dst;
}
inline bool PvzFsrSrRecordMaskTransfer(VkCommandBuffer cmd,VkImage src,VkImage dst,uint32_t width,uint32_t height,
    PFN_vkCmdPipelineBarrier barrier,PFN_vkCmdBlitImage blit){
    if(!cmd||!src||!dst||src==dst||!width||!height||!barrier||!blit)return false;
    VkImageMemoryBarrier b[2]{};
    for(int i=0;i<2;++i){
        b[i].sType=VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER;
        b[i].oldLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL;
        b[i].newLayout=i?VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL:VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
        b[i].srcQueueFamilyIndex=b[i].dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;
        b[i].image=i?dst:src;b[i].subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};
        b[i].srcAccessMask=VK_ACCESS_MEMORY_READ_BIT|VK_ACCESS_MEMORY_WRITE_BIT;
        b[i].dstAccessMask=i?VK_ACCESS_TRANSFER_WRITE_BIT:VK_ACCESS_TRANSFER_READ_BIT;
    }
    barrier(cmd,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,0,nullptr,0,nullptr,2,b);
    VkImageBlit r{};r.srcSubresource=r.dstSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1};
    r.srcOffsets[1]=r.dstOffsets[1]={(int32_t)width,(int32_t)height,1};
    blit(cmd,src,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,dst,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,1,&r,VK_FILTER_NEAREST);
    for(auto& x:b){
        x.oldLayout=x.newLayout;x.newLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL;
        x.srcAccessMask=x.dstAccessMask;x.dstAccessMask=VK_ACCESS_MEMORY_READ_BIT|VK_ACCESS_MEMORY_WRITE_BIT;
    }
    barrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,0,0,nullptr,0,nullptr,2,b);
    return true;
}
