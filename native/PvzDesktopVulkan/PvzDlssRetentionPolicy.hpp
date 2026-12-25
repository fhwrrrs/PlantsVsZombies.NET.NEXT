#pragma once
#include "PvzDlssExtentPolicy.hpp"
namespace pvzdlss {
// The SDK's optional retain mode is only for a proven temporary suspension.
// It keeps one vendor context, never a collection of old contexts. A caller
// must drain GPU work and retire application-owned tags before ExplicitRelease.
struct FgRetentionPolicy {
    bool retainedAllocation=false; // may remain true across a same-extent resume
    FgExtent extent{};
    constexpr bool OffRetainFlag(bool temporary) const {
        // Once retained mode has been used, permanent off uses OFF+retain,
        // followed by explicit slFreeResources after GPU/tag retirement.
        return temporary||retainedAllocation;
    }
    constexpr bool CompatibleResume(const FgExtent& e) const {
        return !retainedAllocation||extent==e;
    }
    constexpr bool NeedsExplicitRelease(bool temporary) const {
        return !temporary&&retainedAllocation;
    }
    constexpr void OffAccepted(bool retain,const FgExtent& lastActive) {
        retainedAllocation=retain;extent=retain?lastActive:FgExtent{};
    }
    constexpr void ExplicitReleaseAccepted(){retainedAllocation=false;extent={};}
    constexpr void ResetSession(){ExplicitReleaseAccepted();}
};
}
