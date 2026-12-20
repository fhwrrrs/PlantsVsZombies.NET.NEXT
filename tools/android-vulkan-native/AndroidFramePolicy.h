#pragma once
#include <vulkan/vulkan.h>
constexpr bool AndroidFramePresented(VkResult r) { return r==VK_SUCCESS || r==VK_SUBOPTIMAL_KHR; }
constexpr bool AndroidFrameWaiting(VkResult r) { return r==VK_NOT_READY || r==VK_TIMEOUT; }
constexpr bool AndroidWsiNeedsChain(VkResult r) {
    return r==VK_ERROR_OUT_OF_DATE_KHR || r==VK_ERROR_SURFACE_LOST_KHR;
}
constexpr bool AndroidNeedsWsiUpdate(bool hasChain, bool rejected, unsigned boundGeneration, unsigned clientGeneration,
    int priorWidth, int priorHeight, int drawableWidth, int drawableHeight) {
    return !hasChain||rejected||(boundGeneration!=0&&boundGeneration!=clientGeneration)||
        (priorWidth!=0&&(priorWidth!=drawableWidth||priorHeight!=drawableHeight));
}
