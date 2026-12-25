#pragma once
// Pure format selection for the private DLSS render-resolution velocity depth only.
// The Streamline 2.14.16 format table lacks D16_UNORM. Its D32_SFLOAT mapping
// is exact; do not lie about the original VkImage's format or request unsupported sampling.
namespace pvzdlss {
constexpr VkFormat compatibleDepthFormat(VkFormat original,bool privateVelocity,VkFormatFeatureFlags d32Features) noexcept {
    constexpr VkFormatFeatureFlags needed=VK_FORMAT_FEATURE_DEPTH_STENCIL_ATTACHMENT_BIT|VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT;
    return privateVelocity&&original==VK_FORMAT_D16_UNORM&&(d32Features&needed)==needed
        ?VK_FORMAT_D32_SFLOAT:original;
}
}
