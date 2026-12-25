#if DESKTOP_VULKAN
using System;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using Lawn;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Microsoft.Xna.Framework.Graphics.PackedVector;
using Microsoft.Xna.Framework.Input;
namespace Sexy;

// Internal moving scene investigation. F8 switches on actual SDK only after full original-order pixel parity.
// A frame with missing/unsupported geometry or intersecting early HUD uses the original full image.
// No duplicate game Draw, no altered simulation, no fake motion/depth, no frame generation.
internal sealed class DesktopTemporalRenderer:IDisposable
{
    private const int BaseW=800,H=480;
    private int W=BaseW,OW=1800,OH=1080;
    private AdaptiveSrLayout layout;
    private bool adaptiveConfigured,providerExtentReady=true,wideWitnessLogged,temporalSuspended=true;
    private string previousFgLayout;
    private Texture2D backdropTexture;
    private bool wideCaptureAccepted;
    private readonly WideBackdropOpacity wideOpacity;
    private int desiredWideMax=BaseW;
    private Rectangle backdropRegion;
    private int backdropSourceX,backdropTop;
    // Opt-in 900×540 actual geometry raster for the DLSS-M fair comparison.
    // Both SDK and RAW comparison inputs use 900×540; simulation/capture still 800×480.
    private int IW=900,IH=540;
    internal static RenderTarget2D SceneTarget {get;set;}
    internal static int TargetWidth => SceneTarget?.Width ?? 0;
    internal static int TargetHeight => SceneTarget?.Height ?? 0;
    private const int DisplayWarmupRealFrames=8;
    // A transient unsupported primitive must not cause repeated expensive
    // vendor feature destruction / creation. Require stable measured scene
    // correspondence before rearming FG; SR can continue on valid masked
    // frames. No invalid or guessed motion is sent to FG.
    internal const int FgMotionRearmFrames=12;
    private int fgStableMotionFrames,fgUnconfirmedStarts;
    internal const int FgMaxUnconfirmedStarts=3;
    internal static bool CanTryFg(bool alreadyActive,int unconfirmed)=>alreadyActive||unconfirmed<FgMaxUnconfirmedStarts;
    internal static int ObserveFgStart(int unconfirmed,bool newStart,bool confirmed)=>confirmed?0:newStart?Math.Min(FgMaxUnconfirmedStarts,unconfirmed+1):unconfirmed;
    internal static int NextFgMotionCount(int count,bool valid)=>valid?Math.Min(FgMotionRearmFrames,count+1):0;
    private bool FgMotionReady=>fgStableMotionFrames>=FgMotionRearmFrames;
    private readonly GraphicsDevice device;
    private readonly Main host;
    private readonly ScreenScales sourceScale=new();
    private SpriteBatch batch;
    private Effect decode,encode;
    private RenderTarget2D raw,rawOriginal,parity,world,linear,hud;

    private Texture2D output;
    private TemporalColorRenderer colorReplay;
    private TemporalAuxiliaryRenderer auxiliary;
    private bool wanted,parityPending,parityPassed,parityFailed,initialized,failed,outputPending,outputVerified;
    private int historyFrames;
    private bool fsrSelected,fsrInitialized,fsrTimingActive;
    private Texture2D fsrExposure;
    private Vector2 lastFsrProjection;
    private static bool FsrSrRequested=>UnifiedSrOptions.Enabled;
    private string ProviderName=>DlssSelected?"DLSS4.5 M":fsrSelected?"FSR3.1.6":"XeSS3.0.2";
    private UnifiedSrMode configuredMode=UnifiedSrMode.Off;
    private bool DlssSelected=>UnifiedSrOptions.Enabled&&configuredMode==UnifiedSrMode.Dlss;
    private UnifiedFgMode configuredFg;
    private bool dlssFgConfigured,dlssFgSuspended,dlssCombinedBlocked;
    private int dlssSuspendedFrames;
    internal const int FgRetainMaxWaitFrames=120;
    private DlssSharedFramePlan dlssFramePlan;
    private Vector2 dlssFrameVendorJitter;
    private RenderTarget2D fgColor;
    private static bool DlssFgRuntime=>UnifiedSrOptions.Enabled;
    [DllImport("mgruntime",CallingConvention=CallingConvention.Cdecl,ExactSpelling=true)]
    private static extern int MGG_PvZSR_Configure(IntPtr device,int iw,int ih,int ow,int oh);
    [DllImport("mgruntime",CallingConvention=CallingConvention.Cdecl,ExactSpelling=true)]
    private static extern int MGG_PvZSR_GetExtent(IntPtr device,out int w,out int h);
    [DllImport("mgruntime",CallingConvention=CallingConvention.Cdecl,ExactSpelling=true)]
    private static extern int MGG_PvZDLSSG_Prepare(IntPtr device,IntPtr color,IntPtr ui,IntPtr velocity,int x,int y,int w,int h,float jx,float jy,int reset);
    [DllImport("mgruntime",CallingConvention=CallingConvention.Cdecl,ExactSpelling=true)]
    private static extern int MGG_PvZDLSSG_Disable(IntPtr device);
    [DllImport("mgruntime",CallingConvention=CallingConvention.Cdecl,ExactSpelling=true)]
    private static extern int MGG_PvZDLSSG_SuspendTransient(IntPtr device);
    [DllImport("mgruntime",CallingConvention=CallingConvention.Cdecl,ExactSpelling=true)]
    private static extern int MGG_PvZDLSSG_GetStatus(IntPtr device);
    [DllImport("mgruntime",CallingConvention=CallingConvention.Cdecl,ExactSpelling=true)]
    private static extern int MGG_PvZDLSSG_Simulation(IntPtr device,int start);
    internal static bool BeginSimulation(GraphicsDevice gd,LawnApp app,bool active){
        if(!DlssFgRuntime||UnifiedSrOptions.EffectiveFg!=UnifiedFgMode.Dlss||!active||app?.mBoard==null||app.mGameScene!=GameScenes.Playing||app.mBoard.mPaused||app.mDialogList.Count!=0)return false;
        return MGG_PvZDLSSG_Simulation(Handle(DeviceHandle,gd),1)==0;
    }
    internal static void EndSimulation(GraphicsDevice gd)=>MGG_PvZDLSSG_Simulation(Handle(DeviceHandle,gd),0);
    [DllImport("mgruntime",CallingConvention=CallingConvention.Cdecl,ExactSpelling=true)]
    private static extern int MGG_PvZHybrid_GetOwner(IntPtr device,out ulong epoch);
    [DllImport("mgruntime",CallingConvention=CallingConvention.Cdecl,ExactSpelling=true)]
    private static extern int MGG_PvZHybrid_RequestOwner(IntPtr device,int owner);
    private void PollHybridOwner(LawnApp app){
        if(!UnifiedSrOptions.HybridEnabled)return;
        try{
            var d=Handle(DeviceHandle,device);
            int owner=MGG_PvZHybrid_GetOwner(d,out ulong epoch);
            UnifiedSrOptions.ObserveHybridOwner(owner,epoch);
            int request=UnifiedSrOptions.HybridOwnerRequest(app);
            if(request==0)return;
            // Retire old private temporal targets/history while the old SDK
            // is still active. Native switch occurs only after current Present.
            StopAllFg();ResetTargets();RestoreNormalMapping(app);
            UnifiedSrOptions.RecordHybridRequest(MGG_PvZHybrid_RequestOwner(d,request));
        }catch(EntryPointNotFoundException){UnifiedSrOptions.ObserveHybridOwner(-1,0);}
    }
    private void PollFgRuntime(){
        if(!UnifiedSrOptions.Enabled)return;
        var owner=UnifiedSrOptions.FgRuntime;
        if(owner==UnifiedFgMode.Off)return;
        try{
            bool ready=owner==UnifiedFgMode.Dlss
                ?DlssFgRuntime&&MGG_PvZDLSSG_GetStatus(Handle(DeviceHandle,device))>=0
                :FgRequested&&MGG_PvZFsr31_IsProxyReady(Handle(DeviceHandle,device))==1;
            UnifiedSrOptions.SetFgReadiness(ready?UnifiedFgReadiness.Ready:UnifiedFgReadiness.Unavailable);
        }catch(EntryPointNotFoundException){UnifiedSrOptions.SetFgReadiness(UnifiedFgReadiness.Unavailable);}
    }
    private void SetDlssFgStatus(string status){UnifiedSrOptions.SetFgStatus(status);if(previousDlssFgStatus!=status){previousDlssFgStatus=status;Console.WriteLine("PVZ_DLSSG_MANAGED_STATUS "+status);}}
    private string previousDlssFgStatus;
    private void StopDlssFg(){
        if(dlssFgConfigured||dlssFgSuspended){
            int result=MGG_PvZDLSSG_Disable(Handle(DeviceHandle,device));
            if(result!=0)throw new InvalidOperationException("DLSS FG tag/resource retirement failed "+result);
            dlssFgConfigured=dlssFgSuspended=false;dlssSuspendedFrames=0;
        }
    }
    internal static bool RetentionExpired(int frames)=>frames>=FgRetainMaxWaitFrames;
    private void SuspendDlssFgForMotion(){
        // Only for a valid ordinary scene with a transient incomplete
        // motion set. Pause/menu/resize/mode/provider/errors use StopDlssFg.
        if(dlssFgConfigured){
            try{
                int r=MGG_PvZDLSSG_SuspendTransient(Handle(DeviceHandle,device));
                if(r<0)throw new InvalidOperationException("DLSS FG transient tag retirement failed "+r);
                dlssFgConfigured=false;dlssFgSuspended=r==0;dlssSuspendedFrames=0;
            }catch(EntryPointNotFoundException){StopDlssFg();return;}
        }
        // Bound retention even when the user leaves FG selected but a scene
        // remains ineligible. Permanent OFF always frees explicitly.
        if(dlssFgSuspended&&RetentionExpired(++dlssSuspendedFrames))StopDlssFg();
    }
    private bool AnyFgWanted=>configuredFg!=UnifiedFgMode.Off;
    private void StopAllFg(){
        if(UnifiedSrOptions.Enabled)UnifiedSrOptions.SetFgStatus("WAIT scene");
        StopDlssFg();
        StopFg();
    }
    // Only a normal, actual day board where original opaque background covers the extra area.
    // Keep gameplay, coordinates, camera logic and original HUD positions untouched.
    private int PotentialWideView(LawnApp app){
        desiredWideMax=BaseW;
        if(!UnifiedSrOptions.Enabled||app.mBoard==null||app.mBoard.mBackground!=BackgroundType.Num1Day||app.mBoard.mY!=0)return BaseW;
        var image=app.IsFirstTimeAdventureMode()?Resources.IMAGE_BACKGROUND1UNSODDED:Resources.IMAGE_BACKGROUND1;
        if(image?.Texture==null||image.Texture.IsDisposed||image.GetHeight()<H)return BaseW;
        int left=app.mBoard.mX-(int)(Constants.BOARD_OFFSET*Constants.S);
        int max=Math.Min(AdaptiveSrLayout.MaxWidth,left+image.GetWidth()-1);
        if(left>0||max<=BaseW||image.Texture.Format!=SurfaceFormat.Color||image.Texture.LevelCount!=1)return BaseW;
        backdropTexture=image.Texture;
        backdropRegion=new Rectangle(image.mS,image.mT,image.GetWidth(),image.GetHeight());
        backdropSourceX=image.mS-left;backdropTop=image.mT;
        if(!WideBackdropMath.CanCover(backdropRegion,image.Texture.Width,image.Texture.Height,backdropSourceX,backdropTop,max))return BaseW;
        wideOpacity.Select(backdropTexture,backdropTop);
        return desiredWideMax=max;
    }
    private int MaxWideView(LawnApp app){
        int max=PotentialWideView(app);
        return max>BaseW?wideOpacity.ProvenWidth(backdropSourceX,max):BaseW;
    }
    private bool WideCoverage()=>W<=BaseW||wideCaptureAccepted;
    private bool NativeWideAvailable(LawnApp app){
        if(app.mGameScene!=GameScenes.Playing||app.mBoard==null)return false;
        int max=PotentialWideView(app);
        if(max<=BaseW)return false;
        int proven=wideOpacity.ProvenWidth(backdropSourceX,max);
        // Even with SR/FG both off, allow one actual source capture and
        // bounded negative-proof retries, instead of a self-blocking gate.
        var pp=device.PresentationParameters;
        return AdaptiveSrLayout.Select(pp.BackBufferWidth,pp.BackBufferHeight,
            wideOpacity.PendingOrRetry?max:proven).LogicalWidth>BaseW;
    }
    internal bool MappingActive { get; private set; }
    private void RestoreNormalMapping(LawnApp app){
        MappingActive=false;
        var pp=device.PresentationParameters;app.mScreenScales.Init(pp.BackBufferWidth,pp.BackBufferHeight,BaseW,H);
        Graphics.GetPrimitiveBatch().SetupMatrices();
    }
    private void ApplyMapping(LawnApp app,Rectangle dest,int logicalWidth){
        MappingActive=true;
        var pp=device.PresentationParameters;var scale=app.mScreenScales;
        scale.mWidth=pp.BackBufferWidth;scale.mHeight=pp.BackBufferHeight;scale.mTransX=dest.X;scale.mTransY=dest.Y;scale.mScaleFactor=dest.Height/(float)H;
        Graphics.GetPrimitiveBatch().SetupMatrices();
    }
    private bool ConfigureExtent(LawnApp app){
        if(!UnifiedSrOptions.Enabled)return true;
        var pp=device.PresentationParameters;
        int query=MGG_PvZSR_GetExtent(Handle(DeviceHandle,device),out int actualW,out int actualH);
        // Never confuse client logical dimensions or a pending resize request with actual acquired swapchain.
        if(query!=0||actualW!=pp.BackBufferWidth||actualH!=pp.BackBufferHeight){
            StopAllFg();ResetHistory();adaptiveConfigured=false;Console.WriteLine($"PVZ_SR_WAIT_SURFACE actual={actualW}x{actualH} managed={pp.BackBufferWidth}x{pp.BackBufferHeight} query={query}");return false;
        }
        var next=AdaptiveSrLayout.Select(actualW,actualH,MaxWideView(app));
        if(!next.IsValid)return false;
        if(adaptiveConfigured&&next==layout)return true;
        fgUnconfirmedStarts=0;StopAllFg();
        // Old targets/history retired before SDK reacts to new sizes.
        if(raw!=null){var b=previousBoard;ResetTargets();previousBoard=b;}
        int result=MGG_PvZSR_Configure(Handle(DeviceHandle,device),next.InputWidth,next.InputHeight,next.OutputWidth,next.OutputHeight);
        // Width is a presentation/layout feature, not an SDK feature.
        // Keep the verified native-wide capture even if this SDK cannot
        // accommodate the requested input/output dimensions. Retry only
        // on a new physical extent or a user/provider mode transition.
        providerExtentReady=result==0;
        if(!providerExtentReady)Console.WriteLine("PVZ_SR_EXTENT_NATIVE_FALLBACK same_layout=true result="+result);
        layout=next;W=next.LogicalWidth;IW=next.InputWidth;IH=next.InputHeight;OW=next.OutputWidth;OH=next.OutputHeight;sourceScale.Init(BaseW,H,BaseW,H);
        adaptiveConfigured=true;failed=false;wideWitnessLogged=false;
        Console.WriteLine($"PVZ_ADAPTIVE_SR_CONFIGURED logical={W}x{H} input={IW}x{IH} output={OW}x{OH} surface={pp.BackBufferWidth}x{pp.BackBufferHeight} dest={next.Destination} wide_requested={W>BaseW}");
        return true;
    }
    [DllImport("mgruntime",CallingConvention=CallingConvention.Cdecl,ExactSpelling=true)]
    private static extern int MGG_PvZDLSS45_Init(IntPtr device);
    [DllImport("mgruntime",CallingConvention=CallingConvention.Cdecl,ExactSpelling=true)]
    private static extern int MGG_PvZDLSS45_Execute(IntPtr d,IntPtr color,IntPtr velocity,IntPtr mask,IntPtr output,float jx,float jy,int reset);
    [DllImport("mgruntime",CallingConvention=CallingConvention.Cdecl,ExactSpelling=true)]
    private static extern int MGG_PvZDLSS45_ExecuteShared(IntPtr d,IntPtr color,IntPtr velocity,IntPtr mask,IntPtr output,float jx,float jy,int reset,int sharedFg);
    [DllImport("mgruntime",CallingConvention=CallingConvention.Cdecl,ExactSpelling=true)]
    private static extern int MGG_PvZDLSSG_CanPrepare(IntPtr device);
    private void SyncUnifiedMode(){
        var next=UnifiedSrOptions.EffectiveMode;
        var nextFg=UnifiedSrOptions.EffectiveFg;
        if(next==configuredMode&&nextFg==configuredFg)return;
        dlssCombinedBlocked=false;fgUnconfirmedStarts=0;
        if(!providerExtentReady)adaptiveConfigured=false;
        StopAllFg();
        ResetHistory();previousBoard=null;failed=false;configuredMode=next;configuredFg=nextFg;wanted=next!=UnifiedSrMode.Off;fsrSelected=next==UnifiedSrMode.Fsr;
        fgWanted=nextFg==UnifiedFgMode.Fsr;fsrFgBlocked=false;fgPrepareRejects=0;
        Console.WriteLine("PVZ_UNIFIED_FG_EFFECTIVE "+nextFg);
        Console.WriteLine("PVZ_UNIFIED_SR_EFFECTIVE "+next);
    }
    [DllImport("mgruntime",CallingConvention=CallingConvention.Cdecl,ExactSpelling=true)]
    private static extern int MGG_PvZFsrSr_Init(IntPtr device);
    [DllImport("mgruntime",CallingConvention=CallingConvention.Cdecl,ExactSpelling=true)]
    private static extern int MGG_PvZFsrSr_Jitter(IntPtr device,int frame,out float x,out float y);
    [DllImport("mgruntime",CallingConvention=CallingConvention.Cdecl,ExactSpelling=true)]
    private static extern void MGG_PvZFsrSr_Reset(IntPtr device);
    [DllImport("mgruntime",CallingConvention=CallingConvention.Cdecl,ExactSpelling=true)]
    private static extern int MGG_PvZFsrSr_CopyReactive(IntPtr device,IntPtr paint,IntPtr reactive);
    [DllImport("mgruntime",CallingConvention=CallingConvention.Cdecl,ExactSpelling=true)]
    private static extern int MGG_PvZFsrSr_Execute(IntPtr device,IntPtr color,IntPtr velocity,IntPtr reactive,IntPtr exposure,IntPtr output,float jx,float jy,int reset,float near,float far,float fov,float meters);
    private bool fgWanted,fgConfigured,fgPending,fgCallbackAccepted,fsrFgBlocked;
    private ulong fgCallbackBase;
    private int fgNoCallbackFrames,fgPrepareRejects;
    private Vector2 srSample;
    private string fgStatus="OFF",previousFgStatus;
    private RenderTarget2D fgUI;
    private TemporalAuxiliaryRenderer fgAux;
    private static bool FgRequested=>UnifiedSrOptions.Enabled;
    [DllImport("mgruntime",CallingConvention=CallingConvention.Cdecl,ExactSpelling=true)]
    private static extern int MGG_PvZFsr31_IsProxyReady(IntPtr device);
    [DllImport("mgruntime",CallingConvention=CallingConvention.Cdecl,ExactSpelling=true)]
    private static extern ulong MGG_PvZFsr31_CallbackCount(IntPtr device);
    [DllImport("mgruntime",CallingConvention=CallingConvention.Cdecl,ExactSpelling=true)]
    private static extern int MGG_PvZFsr31_Disable(IntPtr device);
    [DllImport("mgruntime",CallingConvention=CallingConvention.Cdecl,ExactSpelling=true)]
    private static extern int MGG_PvZFsr31_Prepare(IntPtr device,IntPtr velocity,IntPtr ui,int x,int y,int w,int h,float jx,float jy,float near,float far,float fov,float meters);
    private void StopFg(){
        if(fgConfigured||fgPending){int result=MGG_PvZFsr31_Disable(Handle(DeviceHandle,device));if(result!=0)throw new InvalidOperationException("FG disable failed "+result);}
        fgConfigured=fgPending=fgCallbackAccepted=false;fgNoCallbackFrames=0;
    }
    private void SetFgStatus(string value){fgStatus=value;if(UnifiedSrOptions.Enabled)UnifiedSrOptions.SetFgStatus(value.StartsWith("CALLBACK")?"SDK 2X accepted":value.StartsWith("OFF")?"FG blocked":value.Contains("extent")?"WAIT extent":value.Contains("motion")?"WAIT motion":value.Contains("proxy unavailable")?"FG unavailable":"WAIT SDK / scene");if(previousFgStatus!=value){previousFgStatus=value;Console.WriteLine("PVZ_FSR31_STATUS "+value);}}
    private Board previousBoard;
    private string previousStatus,previousUnknownSummary;
    [DllImport("mgruntime",CallingConvention=CallingConvention.Cdecl,ExactSpelling=true)]
    private static extern int MGG_PvZXess3_Init(IntPtr device);
    [DllImport("mgruntime",CallingConvention=CallingConvention.Cdecl,ExactSpelling=true)]
    private static extern int MGG_PvZXess3_ExecuteDynamic(IntPtr d,IntPtr color,IntPtr velocity,IntPtr mask,IntPtr output,float jx,float jy,int reset);
    private static readonly FieldInfo DeviceHandle=typeof(GraphicsDevice).GetField("Handle",BindingFlags.NonPublic|BindingFlags.Instance);
    private static readonly FieldInfo TextureHandle=typeof(Texture).GetField("Handle",BindingFlags.NonPublic|BindingFlags.Instance);
    private static unsafe IntPtr Handle(FieldInfo f,object o)=>f==null?IntPtr.Zero:(IntPtr)Pointer.Unbox(f.GetValue(o));
    private bool? syncBeforeDlssFg;
    internal void UpdatePresentationPolicy(LawnApp app)
    {
        // This runs from Update, never inside a render pass or while a board is active.
        // DLSS FG requires IMMEDIATE; retain the original setting for every other mode.
        if(!OperatingSystem.IsWindows() || app?.mBoard!=null || app?.mGameScene!=GameScenes.Menu) return;
        var manager=GraphicsState.mGraphicsDeviceManager;
        bool want=UnifiedSrOptions.Enabled && UnifiedSrOptions.FgSelected==UnifiedFgMode.Dlss;
        if(want && syncBeforeDlssFg==null)
        {
            syncBeforeDlssFg=manager.SynchronizeWithVerticalRetrace;
            if(syncBeforeDlssFg.Value)
            {
                manager.SynchronizeWithVerticalRetrace=false;
                manager.ApplyChanges();
            }
        }
        else if(!want && syncBeforeDlssFg.HasValue)
        {
            bool restore=syncBeforeDlssFg.Value;
            syncBeforeDlssFg=null;
            if(manager.SynchronizeWithVerticalRetrace!=restore)
            {
                manager.SynchronizeWithVerticalRetrace=restore;
                manager.ApplyChanges();
            }
        }
    }
    internal DesktopTemporalRenderer(GraphicsDevice device,Main host){
        this.device=device;this.host=host;wideOpacity=new WideBackdropOpacity(device);sourceScale.Init(BaseW,H,BaseW,H);
        device.DeviceResetting+=Reset;device.DeviceReset+=Reset;
        SyncUnifiedMode();
        Console.WriteLine($"PVZ_SR_RENDER_INPUT logical={W}x{H} selected={IW}x{IH} output={OW}x{OH} real_geometry_raster=true");

    }
    private void Reset(object sender,EventArgs e){MappingActive=false;wideOpacity.CancelPending();ResetTargets();}
    private void ResetTargets(){

        StopDlssFg();fgColor?.Dispose();fgColor=null;adaptiveConfigured=false;
        DesktopTemporalRenderer.SceneTarget=null;
        StopFg();fgUI?.Dispose();fgUI=null;fgAux?.Dispose();fgAux=null;
        fsrExposure?.Dispose();fsrExposure=null;fsrInitialized=false;
        rawOriginal?.Dispose();rawOriginal=null;wideCaptureAccepted=false;
        raw?.Dispose();raw=null;parity?.Dispose();parity=null;world?.Dispose();world=null;
        linear?.Dispose();linear=null;hud?.Dispose();hud=null;output?.Dispose();output=null;
        batch?.Dispose();batch=null;decode?.Dispose();decode=null;encode?.Dispose();encode=null;
        colorReplay?.Dispose();colorReplay=null;auxiliary?.Dispose();auxiliary=null;
        ResetHistory();previousBoard=null;initialized=false;
    }
    private void ResetSdkHistory(){
        dlssFramePlan=default;dlssFrameVendorJitter=Vector2.Zero;
        if(fsrTimingActive){MGG_PvZFsrSr_Reset(Handle(DeviceHandle,device));fsrTimingActive=false;}
        historyFrames=0;outputPending=outputVerified=false;
    }
    private void ResetHistory(){fgStableMotionFrames=0;ResetSdkHistory();parityPending=parityPassed=parityFailed=false;TemporalGeometry.Reset();}
    public void Dispose(){device.DeviceResetting-=Reset;device.DeviceReset-=Reset;wideOpacity.Dispose();ResetTargets();}
    private void Status(string value){if(previousStatus==value)return;previousStatus=value;
        if(UnifiedSrOptions.Enabled)UnifiedSrOptions.SetRenderingStatus(value);
        Console.WriteLine("PVZ_TEMPORAL_STATUS "+value);}
    private string Eligible(LawnApp app){
        if(app.mGameScene!=GameScenes.Playing||app.mBoard==null)return "native outside active board";
        if(app.mBoard.mPaused||app.GetDialog(Dialogs.DIALOG_CONTINUE)!=null||(UnifiedSrOptions.Enabled&&app.mDialogList.Count!=0))return "native paused/modal";
        var pp=device.PresentationParameters;if(pp.BackBufferWidth<320||pp.BackBufferHeight<192)return "native window too small";
        return null;
    }
    private void Prepare(){
        if(raw!=null)return;
        raw=new RenderTarget2D(device,W,H,false,SurfaceFormat.Color,DepthFormat.None,0,RenderTargetUsage.PreserveContents);
        if(W>BaseW)rawOriginal=new RenderTarget2D(device,BaseW,H,false,SurfaceFormat.Color,DepthFormat.None,0,RenderTargetUsage.PreserveContents);
        parity=new RenderTarget2D(device,W,H,false,SurfaceFormat.Color,DepthFormat.None,0,RenderTargetUsage.PreserveContents);
        world=new RenderTarget2D(device,IW,IH,false,SurfaceFormat.Color,DepthFormat.None,0,RenderTargetUsage.PreserveContents);
        linear=new RenderTarget2D(device,IW,IH,false,SurfaceFormat.HalfVector4,DepthFormat.None,0,RenderTargetUsage.PreserveContents);

        hud=new RenderTarget2D(device,OW,OH,false,SurfaceFormat.Color,DepthFormat.None,0,RenderTargetUsage.PreserveContents);
        output=new Texture2D(device,OW,OH,false,SurfaceFormat.HalfVector4);
        colorReplay=new TemporalColorRenderer(device,W);auxiliary=new TemporalAuxiliaryRenderer(device,IW,IH,W);batch=new SpriteBatch(device);
        decode=new Effect(device,File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory,"Graphics","LinearizeJitter.mgfxo")));
        encode=new Effect(device,File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory,"Graphics","EncodeSrgb.mgfxo")));
    }
    private void CaptureOriginal(LawnApp app,GameTime time){
        var scales=app.mScreenScales;var viewport=device.Viewport;var scissor=device.ScissorRectangle;
        var capture=rawOriginal??raw;Rectangle strip=Rectangle.Empty;SamplerState backdropSampler=null;
        string reject=null;wideCaptureAccepted=false;
        try{
            // Run the original game draw ONCE on its exact previous 800x480
            // viewport. Widener never changes widget/hit boxes, camera, input,
            // resolution-dependent game rendering, or reveals offscreen enemies.
            DesktopTemporalRenderer.SceneTarget=capture;app.mScreenScales=sourceScale;
            device.SetRenderTarget(capture);device.ScissorRectangle=capture.Bounds;Graphics.GetPrimitiveBatch().SetupMatrices(BaseW,H);
            // Capture premultiplied paint on transparent only for the
            // candidate wider board. Its RGB is the same as over black;
            // covered contents retain alpha, and the real background can
            // fill the one known half-pixel edge gap without guessing.
            device.Clear(rawOriginal!=null?Color.Transparent:Color.Black);TemporalGeometry.Begin(app.mBoard,capture);
            try{
                app.DrawGame(time);
                if(rawOriginal!=null){
                    wideCaptureAccepted=TemporalGeometry.TryExtendOpaqueBackdrop(backdropTexture,backdropRegion,backdropSourceX,backdropTop,W,
                        out strip,out backdropSampler,out reject);
                }
            }finally{TemporalGeometry.End();}
            if(rawOriginal!=null){
                // The original visual image is composed over black as
                // before. Only the proven right backdrop strip is appended;
                // any uncovered last-column alpha is filled separately.
                DesktopTemporalRenderer.SceneTarget=null;
                bool witnessed=wideCaptureAccepted;
                wideCaptureAccepted=WideRawComposition.Compose(device,batch,raw,rawOriginal,colorReplay,witnessed);
                if(witnessed&&!wideCaptureAccepted)reject="strip_replay_failed";
                if(!wideCaptureAccepted)Console.WriteLine("PVZ_WIDE_COVERAGE_REJECT source="+(reject??"unknown")+" logical="+W+"x"+H);
            }
        }finally{
            DesktopTemporalRenderer.SceneTarget=null;app.mScreenScales=scales;
            device.SetRenderTarget(null);device.Viewport=viewport;device.ScissorRectangle=scissor;Graphics.GetPrimitiveBatch().SetupMatrices();
        }
    }
    private void CheckPreviousParity(){
        if(!parityPending)return;parityPending=false;
        // Once per activation, previous submitted frame only. Not a performance or clock measurement.
        try{
            var a=new Color[W*H];var b=new Color[W*H];raw.GetData(a);parity.GetData(b);
            int max=0,differing=0;long total=0;
            for(int i=0;i<a.Length;i++){
                int dr=Math.Abs(a[i].R-b[i].R),dg=Math.Abs(a[i].G-b[i].G),db=Math.Abs(a[i].B-b[i].B),da=Math.Abs(a[i].A-b[i].A);
                int e=Math.Max(Math.Max(dr,dg),Math.Max(db,da));max=Math.Max(max,e);if(e!=0)differing++;total+=dr+dg+db+da;
            }
            parityPassed=max<=1;parityFailed=!parityPassed;
            Console.WriteLine($"PVZ_TEMPORAL_PARITY pass={parityPassed} pixels={a.Length} differing={differing} max_channel_error={max} sum_error={total} (actual original vs replay)");
        }catch(Exception e){parityFailed=true;Console.WriteLine("PVZ_TEMPORAL_PARITY unavailable "+e.GetType().Name+": "+e.Message);}
    }
    private static float DecodeSrgb(float value)=>value<=.04045f?value/12.92f:MathF.Pow((value+.055f)/1.055f,2.4f);
    private void CheckPreviousSdkOutput(){
        if(!outputPending)return;outputPending=false;
        try{
            // Prior actual submitted frame, source and linear input read from identical 192 logical pixel positions.
            int count=0,nonzero=0,nonfinite=0,worldNonzero=0,linearNonzero=0,linearNonfinite=0;float max=0,maxLinear=0,maxInputError=0;
            foreach(var q in new[]{new Point(1,1),new Point(2,2),new Point(3,3)}){
                var sr=new Rectangle(IW*q.X/4-4,IH*q.Y/4-4,8,8);var rgb=new Color[64];var decoded=new HalfVector4[64];
                world.GetData(0,sr,rgb,0,rgb.Length);linear.GetData(0,sr,decoded,0,decoded.Length);
                for(int i=0;i<rgb.Length;i++){
                    var c=rgb[i].ToVector4();var v=decoded[i].ToVector4();
                    if(Math.Max(c.X,Math.Max(c.Y,c.Z))>1f/255f)worldNonzero++;
                    if(!float.IsFinite(v.X)||!float.IsFinite(v.Y)||!float.IsFinite(v.Z)){linearNonfinite++;continue;}
                    float value=Math.Max(v.X,Math.Max(v.Y,v.Z));maxLinear=Math.Max(maxLinear,value);if(value>1f/4096f)linearNonzero++;
                    maxInputError=Math.Max(maxInputError,Math.Max(Math.Abs(v.X-DecodeSrgb(c.X)),Math.Max(Math.Abs(v.Y-DecodeSrgb(c.Y)),Math.Abs(v.Z-DecodeSrgb(c.Z)))));
                }
                var r=new Rectangle(OW*q.X/4-4,OH*q.Y/4-4,8,8);var pixels=new HalfVector4[64];
                output.GetData(0,r,pixels,0,pixels.Length);
                foreach(var pix in pixels){var v=pix.ToVector4();count++;if(!float.IsFinite(v.X)||!float.IsFinite(v.Y)||!float.IsFinite(v.Z)){nonfinite++;continue;}float c=Math.Max(v.X,Math.Max(v.Y,v.Z));max=Math.Max(max,c);if(c>1f/255f)nonzero++;}
            }
            bool validInput=worldNonzero>0&&linearNonzero>0&&linearNonfinite==0&&maxInputError<=.01f;
            Console.WriteLine($"PVZ_TEMPORAL_INPUT_CHECK provider={ProviderName} pass={validInput} samples={count} world_nonzero={worldNonzero} linear_nonzero={linearNonzero} linear_nonfinite={linearNonfinite} linear_maximum={maxLinear:R} max_decode_error={maxInputError:R}");
            outputVerified=validInput&&nonzero>0&&nonfinite==0;
            Console.WriteLine($"PVZ_TEMPORAL_OUTPUT_CHECK provider={ProviderName} pass={outputVerified} consecutive={historyFrames} samples={count} nonzero={nonzero} nonfinite={nonfinite} maximum={max:R} (previous submitted real SDK frame only)");
            // Do not conceal repeated black output. If valid input, allow at most four actual consecutive real SDK frames.
            if(!validInput||nonfinite!=0||!outputVerified&&historyFrames>=4)failed=true;
        }catch(Exception e){failed=true;Console.WriteLine("PVZ_TEMPORAL_OUTPUT_CHECK unavailable "+e.GetType().Name+": "+e.Message);}
    }
    private static float Halton(int i,int basis){float result=0,f=1;while(i>0){f/=basis;result+=f*(i%basis);i/=basis;}return result-.5f;}
    // Shared gate for both vendors: actual acquired swapchain extent must be
    // identical to the managed framebuffer and all active board raster dimensions.
    // A resize/recreation retires all old resources before SDK use.
    private bool TryGetFgExtent(out Rectangle dest,out int w,out int h){
        var pp=device.PresentationParameters;
        w=pp.BackBufferWidth;h=pp.BackBufferHeight;dest=layout.Destination;
        if(!UnifiedSrOptions.Enabled){
            // Legacy opt-in preview captured a single known configuration.
            dest=new Rectangle(60,0,1800,1080);
            return w==1920&&h==1080;
        }
        if(!adaptiveConfigured||MGG_PvZSR_GetExtent(Handle(DeviceHandle,device),out int aw,out int ah)!=0
            ||!AdaptiveFgLayout.Valid(w,h,aw,ah,W,IW,IH,OW,OH,dest))return false;
        if(!AdaptiveFgLayout.TargetMatches(world.Width,world.Height,IW,IH)
            ||!AdaptiveFgLayout.TargetMatches(hud.Width,hud.Height,OW,OH)
            ||!AdaptiveFgLayout.TargetMatches(output.Width,output.Height,OW,OH))return false;
        if(fgUI!=null&&!AdaptiveFgLayout.TargetMatches(fgUI.Width,fgUI.Height,w,h)
           ||fgColor!=null&&!AdaptiveFgLayout.TargetMatches(fgColor.Width,fgColor.Height,w,h)){
            StopAllFg();fgColor?.Dispose();fgColor=null;fgUI?.Dispose();fgUI=null;
        }
        string current=$"provider={configuredFg} acquired={w}x{h} motion_depth={IW}x{IH} hud_color={w}x{h} region={dest} logical={W}x{H}";
        if(current!=previousFgLayout){previousFgLayout=current;Console.WriteLine("PVZ_ADAPTIVE_FG_LAYOUT "+current);}
        return true;
    }
    // Actual scene 2x study: no SR uses unjittered raw world; combined mode uses the exact
    // same successfully validated XeSS world output and actual same-frame jittered FG geometry.
    private bool TryPresentFg(bool superResolved=false){
        if(!FgRequested||!fgWanted||!host.IsActive){StopFg();return false;}
        if(fsrFgBlocked){StopFg();SetFgStatus("OFF persistent SDK rejection");return false;}
        if(!TryGetFgExtent(out var dest,out int w,out int h)){StopFg();SetFgStatus("WAIT actual acquired extent");return false;}
        if(MGG_PvZFsr31_IsProxyReady(Handle(DeviceHandle,device))!=1){StopFg();SetFgStatus("WAIT official proxy unavailable");return false;}
        ulong callbackCount=MGG_PvZFsr31_CallbackCount(Handle(DeviceHandle,device));
        fgCallbackAccepted=fgConfigured&&callbackCount>fgCallbackBase;
        if(fgCallbackAccepted)fgUnconfirmedStarts=0;
        fgCallbackBase=callbackCount;
        fgNoCallbackFrames=fgConfigured&&!fgCallbackAccepted?fgNoCallbackFrames+1:0;
        if(fgNoCallbackFrames>=16){StopFg();fsrFgBlocked=true;SetFgStatus("OFF no successful actual generation callback for 16 prepared frames");return false;}
        if(!CanTryFg(fgConfigured||fgPending,fgUnconfirmedStarts)){StopFg();SetFgStatus("OFF repeated unconfirmed starts; toggle to retry");return false;}
        if(!FgMotionReady||!TemporalVirtualCamera.CanGenerate(TemporalGeometry.Samples,out _,W)){StopFg();SetFgStatus("WAIT stable scene motion");return false;}
        fgAux??=new TemporalAuxiliaryRenderer(device,IW,IH,W);
        fgUI??=new RenderTarget2D(device,w,h,false,SurfaceFormat.Color,DepthFormat.None,0,RenderTargetUsage.PreserveContents);
        Vector2 actual=superResolved?(fsrSelected?lastFsrProjection:srSample):Vector2.Zero;
        // Motion/depth are rasterized at exactly the same input size and
        // logical aspect as the board. Jitter remains in that raster's pixels.
        Vector2 sample=actual;
        if((!superResolved&&(!colorReplay.Replay(world,TemporalGeometry.Samples,TemporalColorRenderer.Selection.WorldOnly)||
           !colorReplay.Replay(hud,TemporalGeometry.Samples,TemporalColorRenderer.Selection.HudOnly)))||
           !fgAux.TryRender(TemporalGeometry.Samples,TemporalGeometry.UnclassifiedPrimitivePaths,sample.X,sample.Y,true,true)){
            StopFg();SetFgStatus("WAIT replay failed");return false;
        }
        // Full output-size premultiplied HUD; no direct HUD when proxy composes it.
        device.SetRenderTarget(fgUI);device.Clear(Color.Transparent);
        batch.Begin(SpriteSortMode.Immediate,BlendState.AlphaBlend,SamplerState.LinearClamp,DepthStencilState.None,RasterizerState.CullNone);
        batch.Draw(hud,dest,Color.White);batch.End();
        device.SetRenderTarget(null);device.Viewport=new Viewport(0,0,w,h);device.ScissorRectangle=new Rectangle(0,0,w,h);device.Clear(Color.Black);
        batch.Begin(SpriteSortMode.Immediate,BlendState.Opaque,SamplerState.LinearClamp,DepthStencilState.None,RasterizerState.CullNone,superResolved?encode:null);
        batch.Draw(superResolved?output:world,dest,Color.White);batch.End();
        Vector2 fgJitter=TemporalJitterConvention.FsrOffset(sample.X,sample.Y);
        int result=MGG_PvZFsr31_Prepare(Handle(DeviceHandle,device),Handle(TextureHandle,fgAux.Velocity),Handle(TextureHandle,fgUI),dest.X,dest.Y,dest.Width,dest.Height,
            fgJitter.X,fgJitter.Y,TemporalVirtualCamera.Near,TemporalVirtualCamera.Far,TemporalVirtualCamera.FovY,TemporalVirtualCamera.ViewSpaceToMeters);
        bool pendingBefore=fgPending,configuredBefore=fgConfigured;
        fgUnconfirmedStarts=ObserveFgStart(fgUnconfirmedStarts,!pendingBefore&&!configuredBefore&&result>=0,false);
        fgPending=result==1;fgConfigured=result==0;
        if(result!=0){
            if(result<0){
                fgPending=pendingBefore;fgConfigured=configuredBefore;StopFg();
                if(++fgPrepareRejects>=3){fsrFgBlocked=true;SetFgStatus("OFF persistent prepare rejected "+result);return false;}
            }
            SetFgStatus(result==1?"WAIT first real frame interval":"WAIT prepare rejected "+result);return false;
        }
        if(fgPrepareRejects!=0)fgPrepareRejects=0;
        SetFgStatus(fgCallbackAccepted?"CALLBACK accepted official FSR 3.1 2x (actual display cadence unverified)":"PREPARE accepted official FSR 3.1; callback/presentation not yet verified");
        if(UnifiedSrOptions.Enabled&&GlobalStaticVars.gLawnApp!=null)ApplyMapping(GlobalStaticVars.gLawnApp,dest,W);
        return true;
    }
    private void Present(bool superResolved){
        var pp=device.PresentationParameters;
        // The SDK still renders the original 1800x1080 board. Fit to any real client, never crop a window smaller than the desktop mode.
        int w=pp.BackBufferWidth,h=pp.BackBufferHeight;
        int dw,dh;if((long)h*W>=(long)w*H){dw=w;dh=w*H/W;}else{dh=h;dw=h*W/H;}
        var dest=UnifiedSrOptions.Enabled&&adaptiveConfigured?layout.Destination:new Rectangle((w-dw)/2,(h-dh)/2,dw,dh);
        if(UnifiedSrOptions.Enabled&&GlobalStaticVars.gLawnApp!=null)ApplyMapping(GlobalStaticVars.gLawnApp,dest,W);

        device.SetRenderTarget(null);device.Viewport=new Viewport(0,0,pp.BackBufferWidth,pp.BackBufferHeight);device.ScissorRectangle=new Rectangle(0,0,pp.BackBufferWidth,pp.BackBufferHeight);device.Clear(Color.Black);
        batch.Begin(SpriteSortMode.Immediate,BlendState.Opaque,SamplerState.LinearClamp,DepthStencilState.None,RasterizerState.CullNone,superResolved?encode:null);
        batch.Draw(superResolved?output:raw,dest,Color.White);batch.End();
        if(superResolved){batch.Begin(SpriteSortMode.Immediate,BlendState.AlphaBlend,SamplerState.LinearClamp,DepthStencilState.None,RasterizerState.CullNone);
            batch.Draw(hud,dest,Color.White);batch.End();}

    }
    private void PresentWideRejected(LawnApp app){
        var pp=device.PresentationParameters;
        var normal=AdaptiveSrLayout.Select(pp.BackBufferWidth,pp.BackBufferHeight,BaseW);
        var dest=normal.Destination;
        device.SetRenderTarget(null);device.Viewport=new Viewport(0,0,pp.BackBufferWidth,pp.BackBufferHeight);device.ScissorRectangle=new Rectangle(0,0,pp.BackBufferWidth,pp.BackBufferHeight);device.Clear(Color.Black);
        batch.Begin(SpriteSortMode.Immediate,BlendState.AlphaBlend,SamplerState.LinearClamp,DepthStencilState.None,RasterizerState.CullNone);
        batch.Draw(rawOriginal??raw,dest,new Rectangle(0,0,BaseW,H),Color.White);batch.End();
        ApplyMapping(app,dest,BaseW);
    }
    private bool TryPresentDlssFg(bool superResolved){
        if(configuredFg!=UnifiedFgMode.Dlss||!DlssFgRuntime)return false;
        if(dlssCombinedBlocked||!CanTryFg(dlssFgConfigured,fgUnconfirmedStarts)){StopDlssFg();SetDlssFgStatus("FG blocked");return false;}
        if(!TryGetFgExtent(out var dest,out int w,out int h)){StopDlssFg();SetDlssFgStatus("WAIT extent");return false;}
        if(!FgMotionReady||!TemporalVirtualCamera.CanGenerate(TemporalGeometry.Samples,out _,W)){SuspendDlssFgForMotion();SetDlssFgStatus("WAIT stable scene motion");return false;}
        if(MGG_PvZDLSSG_CanPrepare(Handle(DeviceHandle,device))!=1){StopDlssFg();SetDlssFgStatus("WAIT update/present");return false;}
        if(superResolved&&!dlssFramePlan.Share){StopDlssFg();SetDlssFgStatus("WAIT shared SR frame");return false;}
        if(!superResolved&&(!colorReplay.Replay(world,TemporalGeometry.Samples,TemporalColorRenderer.Selection.WorldOnly)||
           !colorReplay.Replay(hud,TemporalGeometry.Samples,TemporalColorRenderer.Selection.HudOnly)||
           !auxiliary.TryRender(TemporalGeometry.Samples,TemporalGeometry.UnclassifiedPrimitivePaths,0,0,true,true))){StopDlssFg();SetDlssFgStatus("WAIT replay");return false;}
        // The combined SR path already rasterized the exact complete geometry
        // motion/depth planes and submitted common constants. Do NOT redraw,
        // overwrite or submit independent reset/jitter values for those planes.
        // Standalone FG above uses its own one genuine unjittered raster.
        Vector2 jitter=superResolved?dlssFrameVendorJitter:Vector2.Zero;
        bool commonReset=superResolved?dlssFramePlan.Reset:!dlssFgConfigured;
        fgColor??=new RenderTarget2D(device,w,h,false,SurfaceFormat.Color,DepthFormat.None,0,RenderTargetUsage.PreserveContents);
        fgUI??=new RenderTarget2D(device,w,h,false,SurfaceFormat.Color,DepthFormat.None,0,RenderTargetUsage.PreserveContents);
        Rectangle full=new(0,0,w,h);
        device.SetRenderTarget(fgColor);device.Clear(Color.Black);
        batch.Begin(SpriteSortMode.Immediate,BlendState.Opaque,SamplerState.LinearClamp,DepthStencilState.None,RasterizerState.CullNone,superResolved?encode:null);
        batch.Draw(superResolved?output:world,dest,Color.White);batch.End();
        device.SetRenderTarget(fgUI);device.Clear(Color.Transparent);
        batch.Begin(SpriteSortMode.Immediate,BlendState.AlphaBlend,SamplerState.LinearClamp,DepthStencilState.None,RasterizerState.CullNone);
        batch.Draw(hud,dest,Color.White);batch.End();
        device.SetRenderTarget(null);device.Viewport=new Viewport(0,0,w,h);device.ScissorRectangle=full;device.Clear(Color.Black);
        batch.Begin(SpriteSortMode.Immediate,BlendState.Opaque,SamplerState.PointClamp,DepthStencilState.None,RasterizerState.CullNone);batch.Draw(fgColor,full,Color.White);batch.End();
        batch.Begin(SpriteSortMode.Immediate,BlendState.AlphaBlend,SamplerState.PointClamp,DepthStencilState.None,RasterizerState.CullNone);batch.Draw(fgUI,full,Color.White);batch.End();
        int result=MGG_PvZDLSSG_Prepare(Handle(DeviceHandle,device),Handle(TextureHandle,fgColor),Handle(TextureHandle,fgUI),Handle(TextureHandle,auxiliary.Velocity),dest.X,dest.Y,dest.Width,dest.Height,jitter.X,jitter.Y,commonReset?1:0);
        if(result!=0){StopDlssFg();SetDlssFgStatus("WAIT SDK rejected "+result);}
        else {bool newStart=!dlssFgConfigured;dlssFgConfigured=true;dlssFgSuspended=false;dlssSuspendedFrames=0;int state=MGG_PvZDLSSG_GetStatus(Handle(DeviceHandle,device));
            fgUnconfirmedStarts=ObserveFgStart(fgUnconfirmedStarts,newStart,state==2);
            if(state<0){StopDlssFg();SetDlssFgStatus("WAIT SDK unavailable");}else SetDlssFgStatus(state==2?"SDK 2X accepted":"WAIT SDK output");}
        // Even if rejected, actual full ordinary game image (including HUD) is already drawn.
        if(GlobalStaticVars.gLawnApp!=null)ApplyMapping(GlobalStaticVars.gLawnApp,dest,W);
        return true;
    }
    private bool Dispatch(){
        var source=TemporalGeometry.Samples;
        if(!initialized){int init=DlssSelected?MGG_PvZDLSS45_Init(Handle(DeviceHandle,device)):MGG_PvZXess3_Init(Handle(DeviceHandle,device));Console.WriteLine("PVZ_TEMPORAL_INIT result="+init);if(init!=0){failed=true;return false;}initialized=true;}
        int sample=historyFrames%64+1;float jx=Halton(sample,2),jy=Halton(sample,3);
        bool wantsDlssFg=DlssSelected&&configuredFg==UnifiedFgMode.Dlss&&DlssFgRuntime&&!dlssCombinedBlocked&&CanTryFg(dlssFgConfigured,fgUnconfirmedStarts);
        bool nativeReady=wantsDlssFg&&MGG_PvZDLSSG_CanPrepare(Handle(DeviceHandle,device))==1;
        nativeReady=nativeReady&&TryGetFgExtent(out _,out _,out _);
        bool motionComplete=nativeReady&&FgMotionReady&&TemporalVirtualCamera.CanGenerate(source,out _,W);
        dlssFramePlan=DlssSharedFramePlan.Select(DlssSelected,wantsDlssFg,nativeReady,motionComplete,outputVerified,historyFrames,DisplayWarmupRealFrames,dlssFgConfigured,false);
        dlssFrameVendorJitter=TemporalJitterConvention.VendorOffset(jx,jy);
        srSample=new Vector2(jx,jy);
        if(!colorReplay.Replay(world,source,TemporalColorRenderer.Selection.WorldOnly,jx,jy))return false;
        if(!auxiliary.TryRender(source,TemporalGeometry.UnclassifiedPrimitivePaths,jx,jy,DlssSelected,false,false,DlssSelected&&!dlssFramePlan.Share))return false;
        if(!colorReplay.Replay(hud,source,TemporalColorRenderer.Selection.HudOnly))return false;
        // World was genuinely rasterized with this jitter; do not shift the image a second time.
        device.SetRenderTarget(linear);device.Clear(Color.Black);
        decode.Parameters["JitterSize"].SetValue(new Vector4(0,0,IW,IH));
        batch.Begin(SpriteSortMode.Immediate,BlendState.Opaque,SamplerState.PointClamp,DepthStencilState.None,RasterizerState.CullNone,decode);
        batch.Draw(world,new Rectangle(0,0,IW,IH),Color.White);batch.End();device.SetRenderTarget(null);
        Vector2 vendorJitter=dlssFrameVendorJitter;
        if(historyFrames==0)Console.WriteLine($"PVZ_TEMPORAL_JITTER projection_sample={jx:R},{jy:R} raster_shift={-jx:R},{-jy:R} vendor_xy={vendorJitter.X:R},{vendorJitter.Y:R}");
        int r=DlssSelected?MGG_PvZDLSS45_ExecuteShared(Handle(DeviceHandle,device),Handle(TextureHandle,linear),Handle(TextureHandle,auxiliary.Velocity),Handle(TextureHandle,auxiliary.Mask),Handle(TextureHandle,output),vendorJitter.X,vendorJitter.Y,dlssFramePlan.Reset?1:0,dlssFramePlan.Share?1:0):MGG_PvZXess3_ExecuteDynamic(Handle(DeviceHandle,device),Handle(TextureHandle,linear),Handle(TextureHandle,auxiliary.Velocity),Handle(TextureHandle,auxiliary.Mask),Handle(TextureHandle,output),vendorJitter.X,vendorJitter.Y,historyFrames==0?1:0);
        if(r!=0){
            Console.WriteLine("PVZ_TEMPORAL_SDK_FAILED result="+r);
            if(dlssFramePlan.Share){
                // An SDK failure on the local shared-tag variant must not
                // permanently break the previously working SR-only path.
                // This frame's constants cannot be resubmitted; next frame
                // reinitializes ordinary SR, with FG blocked until user toggle.
                dlssCombinedBlocked=true;StopDlssFg();SetDlssFgStatus("FG blocked");
                initialized=false;failed=false;
                Console.WriteLine("PVZ_DLSSG_SHARED_SR_REJECT FG blocked; SR-only retries next frame with reset");
                ResetSdkHistory();
            }else failed=true;
            return false;
        }
        if(dlssFramePlan.Share&&!dlssFgConfigured)
            Console.WriteLine($"PVZ_DLSSG_SHARED_PLAN actual_same_motion_depth=true reset={dlssFramePlan.Reset} jitter={vendorJitter.X:R},{vendorJitter.Y:R}");
        historyFrames++;
        if((historyFrames==1||historyFrames==4)&&!outputVerified)outputPending=true;
        if((historyFrames==1||historyFrames==64))Console.WriteLine($"PVZ_{(DlssSelected?"DLSS45":"XESS3")}_DYNAMIC_SDK_EXECUTE_ACCEPTED consecutive={historyFrames} real_scene_geometry=true late_hud=true input={IW}x{IH} output={OW}x{OH} generated_frames=0");
        return true;
    }
    // AMD FSR 3.1.6 uses official jitter query, independently rendered alpha coverage,
    // actual virtual depth and actual position deltas. No XeSS mask substitution or sharpening.
    private int DispatchFsr(){
        var source=TemporalGeometry.Samples;
        if(!fsrInitialized){
            int init=MGG_PvZFsrSr_Init(Handle(DeviceHandle,device));
            Console.WriteLine("PVZ_FSR31_SR_MANAGED_INIT result="+init);
            if(init!=0){failed=true;return -1;}
            fsrInitialized=true;
            fsrExposure=new Texture2D(device,1,1,false,SurfaceFormat.Single);
            fsrExposure.SetData(new[]{1f}); // actual fixed SDR display-referred exposure, no auto brightness change
        }
        int jq=MGG_PvZFsrSr_Jitter(Handle(DeviceHandle,device),historyFrames,out float vx,out float vy);
        if(jq!=0){failed=true;return -2;}
        float jx=-vx,jy=-vy;lastFsrProjection=new Vector2(jx,jy);
        if(!colorReplay.Replay(world,source,TemporalColorRenderer.Selection.WorldOnly,jx,jy))return -3;
        if(!auxiliary.TryRender(source,TemporalGeometry.UnclassifiedPrimitivePaths,jx,jy,true,false,true))return -3;
        if(!colorReplay.Replay(hud,source,TemporalColorRenderer.Selection.HudOnly))return -3;
        device.SetRenderTarget(linear);device.Clear(Color.Black);
        decode.Parameters["JitterSize"].SetValue(new Vector4(0,0,IW,IH));
        batch.Begin(SpriteSortMode.Immediate,BlendState.Opaque,SamplerState.PointClamp,DepthStencilState.None,RasterizerState.CullNone,decode);
        batch.Draw(world,new Rectangle(0,0,IW,IH),Color.White);batch.End();device.SetRenderTarget(null);
        if(historyFrames==0)Console.WriteLine($"PVZ_FSR31_SR_MASK_FORMAT paint={auxiliary.FsrPaintMask.Format} actual_texture={auxiliary.FsrMask.Format} transfer=exact_red_channel");
        int copy=MGG_PvZFsrSr_CopyReactive(Handle(DeviceHandle,device),Handle(TextureHandle,auxiliary.FsrPaintMask),Handle(TextureHandle,auxiliary.FsrMask));
        if(copy!=0){failed=true;Console.WriteLine("PVZ_FSR31_SR_MASK_COPY_FAILED result="+copy);return -5;}
        if(historyFrames==0)Console.WriteLine($"PVZ_FSR31_SR_JITTER official={vx:R},{vy:R} projection={jx:R},{jy:R} raster_shift={-jx:R},{-jy:R}");
        fsrTimingActive=true;
        int result=MGG_PvZFsrSr_Execute(Handle(DeviceHandle,device),Handle(TextureHandle,linear),Handle(TextureHandle,auxiliary.Velocity),
            Handle(TextureHandle,auxiliary.FsrMask),Handle(TextureHandle,fsrExposure),Handle(TextureHandle,output),vx,vy,historyFrames==0?1:0,
            TemporalVirtualCamera.Near,TemporalVirtualCamera.Far,TemporalVirtualCamera.FovY,TemporalVirtualCamera.ViewSpaceToMeters);
        if(result==1)return 1;
        if(result!=0){failed=true;Console.WriteLine("PVZ_FSR31_SR_MANAGED_FAILED result="+result);return -4;}
        historyFrames++;
        if((historyFrames==1||historyFrames==4)&&!outputVerified)outputPending=true;
        if((historyFrames==1||historyFrames==64))Console.WriteLine($"PVZ_FSR31_SR_SDK_EXECUTE_ACCEPTED consecutive={historyFrames} real_scene_geometry=true jittered_alpha_mask=true late_hud=true input={IW}x{IH} output={OW}x{OH} rcAS=off generated_frames=0");
        return 0;
    }
    internal bool TryDraw(LawnApp app,GameTime time){
        UnifiedSrOptions.RefreshCapabilities(Handle(DeviceHandle,device));
        if(!UnifiedSrOptions.Enabled){if(previousBoard!=null){StopAllFg();ResetHistory();previousBoard=null;RestoreNormalMapping(app);}return false;}
        if(UnifiedSrOptions.Enabled){
            PollHybridOwner(app);if(!UnifiedSrOptions.HybridSwitchPending)PollFgRuntime();SyncUnifiedMode();
            // Only the actual supported day board can render its real
            // decorative right-side texture when SR/FG is off or waiting.
            // Do not force a 5:3 mapping merely because a vendor is off.
            if(!wanted&&!AnyFgWanted&&!NativeWideAvailable(app)){
                StopAllFg();if(previousBoard!=null){previousBoard=null;ResetHistory();}temporalSuspended=true;
                RestoreNormalMapping(app);Status(UnifiedSrOptions.RestartRequired?(UnifiedSrOptions.HybridEnabled?"native switching renderer":"native restart required"):"native SR off");return false;
            }
        }

        string reason=Eligible(app);
        bool modalRaw=UnifiedSrOptions.Enabled&&reason=="native paused/modal";
        if(reason!=null&&!modalRaw){

            StopAllFg();
            StopAllFg();if(previousBoard!=null){previousBoard=null;ResetHistory();}temporalSuspended=true;if(UnifiedSrOptions.Enabled){RestoreNormalMapping(app);UnifiedSrOptions.SetFgStatus("WAIT scene");}Status(reason);return false;}
        if(previousBoard!=app.mBoard){

            StopAllFg();
            previousBoard=app.mBoard;fgUnconfirmedStarts=0;ResetHistory();}
        // Fair same-resolution RAW control and SDK path, game Draw runs only once.
        try{if(!ConfigureExtent(app)){RestoreNormalMapping(app);Status("native waiting extent");return false;}Prepare();}
        catch(Exception e){ResetTargets();RestoreNormalMapping(app);Status("native setup failed "+e.GetType().Name);return false;}
        bool rawOnly=UnifiedSrOptions.Enabled&&(modalRaw||!host.IsActive||!providerExtentReady||
            (!wanted&&!AnyFgWanted)||failed||parityFailed);
        // Reset once on pause/focus/provider eligibility transition, not on
        // every native-wide frame. Never match across an inactive interval.
        if(rawOnly!=temporalSuspended){StopAllFg();bool rejected=parityFailed;ResetHistory();parityFailed=rejected;temporalSuspended=rawOnly;}
        if(!rawOnly){CheckPreviousParity();if(host.IsActive)CheckPreviousSdkOutput();else ResetSdkHistory();}
        CaptureOriginal(app,time);
        // Probe after the actual current game paint and read on the next
        // Draw. A paused/modal first frame now cannot permanently mark an
        // unrendered GPU conversion target as translucent.
        if(UnifiedSrOptions.Enabled&&desiredWideMax>BaseW)
            wideOpacity.Observe(TemporalGeometry.Samples,backdropSourceX,desiredWideMax);
        if(UnifiedSrOptions.Enabled&&W>BaseW&&!WideCoverage()){
            StopAllFg();ResetHistory();PresentWideRejected(app);Status("native wide coverage rejected (5:3 fallback for this capture only)");return true;
        }
        if(UnifiedSrOptions.Enabled&&W>BaseW&&!wideWitnessLogged){wideWitnessLogged=true;Console.WriteLine($"PVZ_WIDE_COVERAGE_ACCEPTED logical={W}x{H} real_backdrop_triangles=true opaque_source=true no_stretch=true original_scene_capture=800x480 right_source_strip=true seamless_replay=true edge_alpha_composite={TemporalGeometry.WideEdgeComposite}");}
        if(rawOnly||UnifiedSrOptions.Enabled&&(failed||parityFailed)){

            StopAllFg();
            if(!temporalSuspended){bool rejected=parityFailed;ResetHistory();parityFailed=rejected;temporalSuspended=true;}
            Present(false);
            Status(modalRaw?"RAW native wide paused/modal":!host.IsActive?"RAW native wide window inactive":
                !providerExtentReady?"RAW SDK extent rejected, native layout retained":failed||parityFailed?"RAW SDK/output rejected, native layout retained":
                UnifiedSrOptions.RestartRequired?"RAW native wide renderer switching":"RAW native wide SR/FG off");
            return true;
        }
        if(!host.IsActive){

            StopFg();
            StopDlssFg();ResetSdkHistory();Present(false);Status("RAW background window inactive (SR waits until focus resumes)");return true;}

        if(!wanted||failed){
            ResetSdkHistory();
            if((!fgWanted||!FgRequested)&&configuredFg!=UnifiedFgMode.Dlss||wanted&&failed){StopAllFg();Present(false);Status(wanted&&failed?"RAW SDK/output check failed":"RAW bilinear off");return true;}
        }
        if(!TemporalColorRenderer.CanSeparate(TemporalGeometry.Samples,TemporalGeometry.UnclassifiedPrimitivePaths,out reason,W)){
            fgStableMotionFrames=0;ResetSdkHistory();
            StopAllFg();
            Present(false);Status("RAW gate "+reason+(TemporalGeometry.UnclassifiedReason==null?"":" first_unknown="+TemporalGeometry.UnclassifiedReason));return true;
        }
        if(!parityPassed){
            fgStableMotionFrames=0;
            StopAllFg();
            if(!parityFailed&&!parityPending){parityPending=colorReplay.Replay(parity,TemporalGeometry.Samples,TemporalColorRenderer.Selection.OriginalOrder);if(!parityPending)parityFailed=true;}
            Present(false);Status(parityFailed?"RAW replay parity rejected":"RAW verifying actual paint replay");return true;
        }
        fgStableMotionFrames=NextFgMotionCount(fgStableMotionFrames,AnyFgWanted&&TemporalVirtualCamera.CanGenerate(TemporalGeometry.Samples,out _,W));
        if(AnyFgWanted&&!wanted){
            try{if(configuredFg==UnifiedFgMode.Dlss?TryPresentDlssFg(false):TryPresentFg())return true;}
            catch(Exception e){StopAllFg();SetFgStatus("WAIT exception "+e.GetType().Name+" "+e.Message);}
            Present(false);return true;
        }
        if(!fgWanted)StopFg();
        if(configuredFg!=UnifiedFgMode.Dlss)StopDlssFg();
        int known=0,sceneCount=0,invalidWorld=0;
        foreach(var primitive in TemporalGeometry.Samples){
            if(primitive.Current.Paint==TemporalGeometry.PaintClass.Scene)sceneCount++;
            if(primitive.Known)known++;
            else if(primitive.Current.Paint!=TemporalGeometry.PaintClass.Hud)invalidWorld++;
        }
        if(known==0){fgStableMotionFrames=0;ResetSdkHistory();
            StopAllFg();
            Present(false);Status("RAW gate no matched scene correspondence");return true;}

        if(fsrSelected&&FsrSrRequested){
            try{
                if(historyFrames==0||historyFrames==64)Console.WriteLine($"PVZ_FSR31_SR_REACTIVE known_world={known} invalid_world={invalidWorld} alpha_weighted=true current_to_previous_motion=true");
                int r=DispatchFsr();
                if(r==1){StopAllFg();Present(false);Status("RAW waiting first FSR interval");return true;}
                bool success=r==0,active=success&&outputVerified&&historyFrames>=DisplayWarmupRealFrames;
                bool composed=false;
                if(active&&configuredFg==UnifiedFgMode.Fsr)composed=TryPresentFg(true);else StopAllFg();
                if(!composed)Present(active);
                Status(active?(composed?"FSR3.1.6 actual moving SR + FG prepare accepted, display unverified":"FSR3.1.6 actual moving SR"):success?"RAW waiting for stable FSR history":"RAW FSR rejected");
                if(!success){fgStableMotionFrames=0;ResetSdkHistory();Status("RAW FSR rejected, native layout retained");}
            }catch(Exception e){StopAllFg();ResetSdkHistory();failed=true;Console.WriteLine("PVZ_FSR31_SR_FAILED "+e.GetType().Name+": "+e.Message);Present(false);Status("RAW FSR exception");}
            return true;
        }
        if(historyFrames==0||historyFrames==64)Console.WriteLine($"PVZ_TEMPORAL_RPM_POLICY known_world={known} invalid_world={invalidWorld} normal_edges_reactive=false");
        if(historyFrames==0){
            Console.WriteLine($"PVZ_TEMPORAL_MOTION known={known} scene={sceneCount} total={TemporalGeometry.Samples.Count} unknowns_masked=true");
            var reasons=new System.Collections.Generic.SortedDictionary<string,int>();
            foreach(var primitive in TemporalGeometry.Samples){if(primitive.Known||primitive.Current.Paint==TemporalGeometry.PaintClass.Hud)continue;string why=primitive.Current.Key.Scope.Kind+":"+(primitive.Reason??"unknown");reasons.TryGetValue(why,out int n);reasons[why]=n+1;}
            string summary=string.Join(",",reasons);if(summary!=previousUnknownSummary){previousUnknownSummary=summary;Console.WriteLine("PVZ_TEMPORAL_UNKNOWN_MOTION "+summary);}
        }
        try{bool success=Dispatch();bool active=success&&outputVerified&&historyFrames>=DisplayWarmupRealFrames;
            bool fgPrepared=false;
            if(active&&configuredFg==UnifiedFgMode.Dlss)fgPrepared=TryPresentDlssFg(true);
            else if(active&&fgWanted)fgPrepared=TryPresentFg(true);
            else StopAllFg();
            if(!fgPrepared)Present(active);
            Status(success?(active?
                (ProviderName+" actual moving SR"+(fgPrepared?"; FG state separately logged":""))
                :outputVerified?"RAW waiting for stable "+ProviderName+" history":"RAW waiting for SDK output check accepted="+historyFrames+"/4"):"RAW dispatch rejected");
            if(!success){fgStableMotionFrames=0;ResetSdkHistory();Status("RAW SDK rejected, native layout retained");}}
        catch(Exception e){
            StopAllFg();
            ResetSdkHistory();failed=true;Console.WriteLine("PVZ_TEMPORAL_FAILED "+e.GetType().Name+": "+e.Message);Present(false);Status("RAW dispatch exception");}
        return true;
    }
}
#endif
