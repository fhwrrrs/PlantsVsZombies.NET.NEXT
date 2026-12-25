#if DESKTOP_VULKAN
using System;
using System.IO;
using System.Runtime.InteropServices;
using Lawn;

namespace Sexy;

// The menu uses the selected Vulkan device's answer, never the adapter name or
// the mere presence of a DLL. Preferences are machine-local, not part of a player save.
internal static class UnifiedSrOptions
{
    [DllImport("mgruntime", CallingConvention=CallingConvention.Cdecl, ExactSpelling=true)]
    private static extern int MGG_PvZGraphicsCapabilities(IntPtr device);

    private static GraphicsFeatures features;
    private static IntPtr device;
    private static bool queried, unavailableAbi, prefsLoaded, dirty, queued, rejected, saveFailed;
    private static UnifiedSrMode selected;
    private static UnifiedFgMode selectedFg;
    // Raw presentation (2) works without a vendor proxy. Only an explicit FSR
    // FG choice may install its SDK-owned presentation chain (3).
    private const int DlssOwner = 1, RawOwner = 2, FsrFgOwner = 3;
    private static int owner;
    private static ulong ownerEpoch, queuedEpoch;
    private static UnifiedFgReadiness fgReadiness;
    private static string srStatus = "Native", fgStatus = "Waiting for scene";
    private static string PreferencePath => Path.Combine(Environment.GetFolderPath(
        Environment.SpecialFolder.LocalApplicationData), "PlantsVsZombies.NET.NEXT", "graphics-vulkan.ini");

    internal static bool Enabled => queried && features != GraphicsFeatures.None;
    internal static bool HybridEnabled => Enabled;
    internal static bool HasSr => queried && (features & GraphicsFeatures.SuperResolution) != 0;
    internal static bool HasFg => queried && features.HasFgChoice(selected);
    internal static bool HybridSwitchPending => dirty || queued;
    internal static UnifiedFgMode FgRuntime => owner switch {
        DlssOwner => UnifiedFgMode.Dlss, FsrFgOwner => UnifiedFgMode.Fsr, _ => UnifiedFgMode.Off };
    internal static UnifiedSrMode Selected => selected;
    internal static UnifiedFgMode FgSelected => selectedFg;
    private static int Desired => selected == UnifiedSrMode.Dlss || selectedFg == UnifiedFgMode.Dlss ? DlssOwner :
        selectedFg == UnifiedFgMode.Fsr ? FsrFgOwner : RawOwner;
    internal static bool RestartRequired => Desired != owner || HybridSwitchPending;
    internal static UnifiedSrMode EffectiveMode =>
        Enabled && !RestartRequired && features.Allows(selected) ? selected : UnifiedSrMode.Off;
    internal static UnifiedFgMode EffectiveFg =>
        Enabled && !RestartRequired && features.Allows(selectedFg) && FgRuntime == selectedFg &&
        fgReadiness == UnifiedFgReadiness.Ready && GraphicsFeatureSet.Compatible(selected, selectedFg)
            ? selectedFg : UnifiedFgMode.Off;

    internal static void RefreshCapabilities(IntPtr current)
    {
        if (!OperatingSystem.IsWindows() || current == IntPtr.Zero || unavailableAbi) return;
        if (current != device)
        {
            device = current;
            queried = dirty = queued = rejected = false;
            prefsLoaded = false;
            owner = 0; ownerEpoch = queuedEpoch = 0;
            features = GraphicsFeatures.None;
            fgReadiness = UnifiedFgReadiness.Unknown;
        }
        int value;
        try { value = MGG_PvZGraphicsCapabilities(current); }
        catch (Exception ex) when (ex is DllNotFoundException or EntryPointNotFoundException or BadImageFormatException)
        { unavailableAbi = true; return; } // unmodified MonoGame is a supported fallback
        ApplyCapabilities(value);
    }

    private static void ApplyCapabilities(int value)
    {
        if (value < 0) return; // native owner transition or initial acquire; not a capability loss
        var confirmed = (GraphicsFeatures)value & GraphicsFeatures.All;
        if (queried && confirmed == features) return;
        queried = true;
        features = confirmed;
        if (!prefsLoaded) { ReadPreferences(); prefsLoaded = true; }
        if (!features.Allows(selected)) selected = UnifiedSrMode.Off;
        if (!features.Allows(selectedFg) || !GraphicsFeatureSet.Compatible(selected, selectedFg))
            selectedFg = UnifiedFgMode.Off;
        if (!queued) dirty = Desired != owner;
    }

    private static bool ConfigError(Exception ex) =>
        ex is IOException or UnauthorizedAccessException or ArgumentException or NotSupportedException;
    private static void ReadPreferences()
    {
        selected = UnifiedSrMode.Off;
        selectedFg = UnifiedFgMode.Off;
        try
        {
            var path = PreferencePath;
            if (!File.Exists(path) || new FileInfo(path).Length > 256) return;
            foreach (var line in File.ReadLines(path))
            {
                if (line.StartsWith("sr=")) selected = line.Substring(3) switch {
                    "Dlss" => UnifiedSrMode.Dlss, "Fsr" => UnifiedSrMode.Fsr, "Xess" => UnifiedSrMode.Xess, _ => UnifiedSrMode.Off };
                if (line.StartsWith("fg=")) selectedFg = line.Substring(3) switch {
                    "Dlss" => UnifiedFgMode.Dlss, "Fsr" => UnifiedFgMode.Fsr, _ => UnifiedFgMode.Off };
            }
        }
        catch (Exception ex) when (ConfigError(ex)) { }
    }

    private static void Choose(UnifiedSrMode sr, UnifiedFgMode fg)
    {
        selected = sr; selectedFg = fg;
        dirty = Desired != owner; rejected = false; saveFailed = false;
        srStatus = "Waiting for scene"; fgStatus = "Waiting for scene";
        string temp = null;
        try
        {
            var path = PreferencePath;
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            temp = path + "." + Guid.NewGuid().ToString("N") + ".tmp";
            File.WriteAllText(temp, $"sr={sr}\nfg={fg}\n");
            File.Move(temp, path, true);
        }
        catch (Exception ex) when (ConfigError(ex)) { saveFailed = true; }
        finally { if (temp != null) try { File.Delete(temp); } catch (Exception ex) when (ConfigError(ex)) {} }
    }

    internal static bool MainMenuContext(bool fromSelector, GameScenes scene, bool hasBoard, bool hasSelector, bool loaded, bool exiting)
        => fromSelector && scene == GameScenes.Menu && !hasBoard && hasSelector && loaded && !exiting;
    internal static bool CanChangeFromMenu(LawnApp app, bool fromSelector) =>
        Enabled && app != null && MainMenuContext(fromSelector, app.mGameScene, app.mBoard != null, app.mGameSelector != null,
            app.mLoadingThreadCompleted, app.mShutdown || app.mCloseRequest || app.WantsToExit);
    private static bool CanInteract(LawnApp app, bool fromSelector, Dialog dialog) =>
        !queued && CanChangeFromMenu(app, fromSelector) && dialog != null &&
        ReferenceEquals(app.GetDialog(2), dialog) && ReferenceEquals(app.mDialogList.Last?.Value, dialog);

    internal static void Cycle(LawnApp app, bool fromSelector, Dialog dialog)
    {
        if (!HasSr || !CanInteract(app, fromSelector, dialog)) return;
        var next = features.NextSr(selected);
        Choose(next, GraphicsFeatureSet.Compatible(next, selectedFg) ? selectedFg : UnifiedFgMode.Off);
    }
    internal static void CycleFg(LawnApp app, bool fromSelector, Dialog dialog)
    {
        if (HasFg && CanInteract(app, fromSelector, dialog))
            Choose(selected, features.NextFg(selectedFg, selected));
    }

    internal static int HybridOwnerRequest(LawnApp app)
    {
        if (!dirty || queued || !CanChangeFromMenu(app, true)) return 0;
        if (Desired == owner) { dirty = false; return 0; }
        return Desired;
    }
    internal static void RecordHybridRequest(int result)
    {
        dirty = false; queued = result == 0; rejected = result < 0;
        if (queued) { queuedEpoch = ownerEpoch; fgReadiness = UnifiedFgReadiness.Unknown; }
    }
    internal static void ObserveHybridOwner(int active, ulong epoch)
    {
        if (active == 0) return;
        int next = active is DlssOwner or RawOwner or FsrFgOwner ? active : 0;
        if (next != owner) fgReadiness = UnifiedFgReadiness.Unknown;
        owner = next;
        ownerEpoch = epoch;
        if (active < 0 || (queued && (Desired == owner || epoch != queuedEpoch)))
        {
            rejected = active < 0 || Desired != owner;
            dirty = queued = false;
        }
        else if (owner == Desired && !queued) dirty = false;
    }

    internal static void SetFgReadiness(UnifiedFgReadiness value) => fgReadiness = value;
    internal static void SetFgStatus(string value) => fgStatus = value ?? "Waiting for scene";
    internal static void SetRenderingStatus(string value) => srStatus = value ?? "Native";
    internal static string LabelText => selected switch {
        UnifiedSrMode.Dlss => "SR: DLSS M", UnifiedSrMode.Fsr => "SR: FSR 3.1", UnifiedSrMode.Xess => "SR: XeSS 3", _ => "SR: OFF" };
    internal static string FgLabel => selectedFg switch {
        UnifiedFgMode.Dlss => "FG: DLSS 2X", UnifiedFgMode.Fsr => "FG: FSR 2X", _ => "FG: OFF" };
    private static string SwitchStatus => saveFailed ? "Not saved" : rejected ? "Switch failed" : HybridSwitchPending ? "Switching" : null;
    internal static string StatusText => SwitchStatus ?? (selected == UnifiedSrMode.Off ? "Native" :
        srStatus.Contains("fail", StringComparison.OrdinalIgnoreCase) || srStatus.Contains("reject", StringComparison.OrdinalIgnoreCase) ? "Native fallback" : "Super resolution");
    internal static string FgStatusText => SwitchStatus ?? (selectedFg == UnifiedFgMode.Off ? "Frame generation" :
        fgReadiness == UnifiedFgReadiness.Unavailable ? "Unavailable" :
        fgStatus.Contains("block", StringComparison.OrdinalIgnoreCase) ? "Scene unavailable" : "Next game frame");
}
#endif
