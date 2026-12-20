#pragma once

#include <vulkan/vulkan.h>

// These are the only operations on the Android presentation image:
// draw/resolve as a color attachment, and read it as a blit source for the
// public GetBackBufferData API. Uploads, copies to temporary images and mip
// blits target ordinary/offscreen images, not the presentation image.
constexpr VkImageUsageFlags AndroidBackBufferUsage =
    VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT | VK_IMAGE_USAGE_TRANSFER_SRC_BIT;
constexpr auto AndroidBackBufferTransform = VK_SURFACE_TRANSFORM_IDENTITY_BIT_KHR;

struct AndroidSwapchainPolicy
{
    VkImageUsageFlags missingUsage;
    bool hasIdentity;
    VkCompositeAlphaFlagBitsKHR alpha;

    constexpr bool SupportsSwapchain() const
    {
        return missingUsage == 0 && hasIdentity && alpha != 0;
    }
};

constexpr AndroidSwapchainPolicy SelectAndroidSwapchainPolicy(const VkSurfaceCapabilitiesKHR& caps)
{
    // SDL's ordinary game window provides the platform default composition
    // when INHERIT is reported. PRE/POST describe pixel representations at
    // the OS compositor boundary; this backend does not negotiate them.
    VkCompositeAlphaFlagBitsKHR alpha{};
    if (caps.supportedCompositeAlpha & VK_COMPOSITE_ALPHA_OPAQUE_BIT_KHR)
        alpha = VK_COMPOSITE_ALPHA_OPAQUE_BIT_KHR;
    else if (caps.supportedCompositeAlpha & VK_COMPOSITE_ALPHA_INHERIT_BIT_KHR)
        alpha = VK_COMPOSITE_ALPHA_INHERIT_BIT_KHR;

    return {AndroidBackBufferUsage & ~caps.supportedUsageFlags,
            (caps.supportedTransforms & AndroidBackBufferTransform) != 0, alpha};
}
