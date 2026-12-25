#if DESKTOP_VULKAN
namespace Sexy;

// One common-constants submission for a real game frame. FG can share only a
// current SR dispatch whose true motion/depth are complete and present-ready.
// Both effects use this reset decision; mode activation never overwrites the
// SR common constants after evaluation.
internal readonly record struct DlssSharedFramePlan(bool Share, bool Reset)
{
    internal static DlssSharedFramePlan Select(bool srSelected,bool fgRequested,bool nativeReady,
        bool motionComplete,bool priorOutputVerified,int historyFrames,int displayWarmup,bool fgConfigured,bool probe){
        bool share=srSelected&&fgRequested&&nativeReady&&motionComplete&&priorOutputVerified&&
            historyFrames>=displayWarmup-1&&!probe;
        return new(share,historyFrames==0||(share&&!fgConfigured));
    }
}
#endif
