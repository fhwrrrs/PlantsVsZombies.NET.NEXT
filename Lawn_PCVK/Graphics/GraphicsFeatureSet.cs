using System;

namespace Sexy;

[Flags]
internal enum GraphicsFeatures
{
    None = 0, DlssSr = 1, FsrSr = 2, XessSr = 4, DlssFg = 8, FsrFg = 16,
    SuperResolution = DlssSr | FsrSr | XessSr,
    FrameGeneration = DlssFg | FsrFg,
    All = SuperResolution | FrameGeneration
}
internal enum UnifiedSrMode { Off, Dlss, Fsr, Xess }
internal enum UnifiedFgMode { Off, Dlss, Fsr }
internal enum UnifiedFgReadiness { Unknown, Ready, Unavailable }

internal static class GraphicsFeatureSet
{
    internal static bool Allows(this GraphicsFeatures features, UnifiedSrMode mode) => mode switch
    {
        UnifiedSrMode.Off => true,
        UnifiedSrMode.Dlss => (features & GraphicsFeatures.DlssSr) != 0,
        UnifiedSrMode.Fsr => (features & GraphicsFeatures.FsrSr) != 0,
        UnifiedSrMode.Xess => (features & GraphicsFeatures.XessSr) != 0,
        _ => false
    };

    internal static bool Allows(this GraphicsFeatures features, UnifiedFgMode mode) => mode switch
    {
        UnifiedFgMode.Off => true,
        UnifiedFgMode.Dlss => (features & GraphicsFeatures.DlssFg) != 0,
        UnifiedFgMode.Fsr => (features & GraphicsFeatures.FsrFg) != 0,
        _ => false
    };

    // Streamline owns presentation for DLSS; FidelityFX/XeSS use the other owner.
    internal static bool Compatible(UnifiedSrMode sr, UnifiedFgMode fg) =>
        sr == UnifiedSrMode.Off || fg == UnifiedFgMode.Off ||
        (sr == UnifiedSrMode.Dlss) == (fg == UnifiedFgMode.Dlss);

    internal static UnifiedSrMode NextSr(this GraphicsFeatures f, UnifiedSrMode current)
    {
        for (int i = 1; i <= 4; ++i)
        {
            var next = (UnifiedSrMode)(((int)current + i) % 4);
            if (f.Allows(next)) return next;
        }
        return UnifiedSrMode.Off;
    }

    internal static UnifiedFgMode NextFg(this GraphicsFeatures f, UnifiedFgMode current, UnifiedSrMode sr)
    {
        for (int i = 1; i <= 3; ++i)
        {
            var next = (UnifiedFgMode)(((int)current + i) % 3);
            if (f.Allows(next) && Compatible(sr, next)) return next;
        }
        return UnifiedFgMode.Off;
    }

    internal static bool HasFgChoice(this GraphicsFeatures f, UnifiedSrMode sr) =>
        f.NextFg(UnifiedFgMode.Off, sr) != UnifiedFgMode.Off;
}
