using System.Runtime.InteropServices;
using Android.App;
using Android.Content;
using Android.Content.PM;
using Android.OS;
using Android.Util;
using Android.Views;
using Android.Widget;
using Microsoft.Xna.Framework;
using Pvz.Astra.AndroidVk;

namespace Pvz.Next.AndroidVk.Host;

[Activity(Name="net.pvznext.lawnvk.LauncherActivity", Exported=true, MainLauncher=true,
    ScreenOrientation=ScreenOrientation.SensorLandscape, ConfigurationChanges=
    ConfigChanges.Orientation|ConfigChanges.ScreenSize|ConfigChanges.ScreenLayout|ConfigChanges.KeyboardHidden|ConfigChanges.Density|ConfigChanges.UiMode)]
public sealed class LauncherActivity : Activity
{
    private const string Tag="PvZVulkan";
    private const int PickResources=1, PlayGame=2;
    private const string GameActivity="net.pvznext.lawnvk.SdlGameActivity";
    private static readonly object LaunchLock=new();
    private static PendingGame? launch;
    private static nint hostHandle, graphicsHandle;
    private static bool registeredResolvers;
    private static string? launchError;
    private Button? selectButton,playButton;
    private TextView? status;
    private CancellationTokenSource? importing;

    private sealed class PendingGame(string content,string save,string native)
    {
        internal readonly string Content=content, Save=save, Native=native;
        internal bool Running;
    }

    [UnmanagedFunctionPointer(CallingConvention.Cdecl)] private delegate int Entry();
    private static readonly Entry Runner=Run;
    [DllImport("pvzvkmanagedhost",CallingConvention=CallingConvention.Cdecl,EntryPoint="Pvz_RegisterRunner")]
    private static extern int Register(nint callback);

    private string DataPath(string child)=>Path.Combine(FilesDir!.AbsolutePath,child);

    private bool awaitingGame, launchFailed;

    // Only the app-specific external directory is inspected; never request shared storage access.
    private string? ReadyContent()
    {
        try { return ContentImport.Active(DataPath("game-assets")) ?? ContentImport.Placed(GetExternalFilesDir(null)?.AbsolutePath); }
        catch(Exception ex) when(ex is IOException or UnauthorizedAccessException){return null;}
    }

    protected override void OnCreate(Bundle? state)
    {
        base.OnCreate(state);
        awaitingGame=state?.GetBoolean("game-child")??false;
        lock(LaunchLock)awaitingGame=awaitingGame&&launch is not null;
        if(awaitingGame)return; // Android restores its existing SDL child above this activity.
        if(ReadyContent() is not null){Play();return;}
        ShowSetup();
    }

    protected override void OnSaveInstanceState(Bundle state)
    {
        state.PutBoolean("game-child",awaitingGame);
        base.OnSaveInstanceState(state);
    }

    private void ShowSetup()
    {
        if(status is not null)return;
        var scroll=new ScrollView(this);
        var column=new LinearLayout(this){Orientation=Orientation.Vertical};
        int padding=(int)(24*(Resources?.DisplayMetrics?.Density??1));
        column.SetPadding(padding,padding,padding,padding);
        column.AddView(new TextView(this){Text="PvZ NEXT",TextSize=24});
        column.AddView(new TextView(this){Text="首次启动需要游戏资源。请选择你拥有的 GL 版 ZIP（第一层为 Content/）；导入后会直接进入游戏。"});
        selectButton=new Button(this){Text="导入 GL 资源 ZIP"};
        selectButton.Click+=(_,_)=>ChooseResources();
        column.AddView(selectButton);
        playButton=new Button(this){Text="开始游戏"};
        playButton.Click+=(_,_)=>Play();
        column.AddView(playButton);
        status=new TextView(this){AccessibilityLiveRegion=AccessibilityLiveRegion.Polite};
        column.AddView(status);
        scroll.AddView(column);
        SetContentView(scroll);
        Refresh();
    }

    protected override void OnResume()
    {
        base.OnResume();
        if(awaitingGame)return;
        if(!launchFailed&&importing is null&&ReadyContent() is not null){Play();return;}
        Refresh();
    }

    protected override void OnDestroy()
    {
        importing?.Cancel();
        base.OnDestroy();
    }

    private void Refresh(string? message=null)
    {
        if(IsDestroyed||status is null||selectButton is null||playButton is null)return;
        bool active=false;
        try { active=ReadyContent() is not null; }
        catch(Exception ex) when(ex is IOException or UnauthorizedAccessException)
        { message??="无法读取应用资源，请重新导入。"; }
        bool busy;
        lock(LaunchLock)
        {
            busy=launch is not null;
        }
        selectButton.Enabled=importing is null&&!busy;
        playButton.Visibility=active?ViewStates.Visible:ViewStates.Gone;
        playButton.Enabled=active&&importing is null&&!busy;
        status.Text=message??(importing is not null?"正在校验并导入资源…":
            busy?"游戏正在运行。":active?"已导入资源。":"请先导入 GL 资源 ZIP。");
    }

    private void ChooseResources()
    {
        if(importing is not null)return;
        var pick=new Intent(Intent.ActionOpenDocument)
            .AddCategory(Intent.CategoryOpenable).SetType("*/*");
        pick.PutExtra(Intent.ExtraMimeTypes,new[]{"application/zip","application/x-zip-compressed","application/octet-stream"});
        try { StartActivityForResult(pick,PickResources); }
        catch(ActivityNotFoundException){Refresh("此设备没有可用的文件选择器。");}
    }

    protected override void OnActivityResult(int requestCode,Result resultCode,Intent? data)
    {
        base.OnActivityResult(requestCode,resultCode,data);
        if(requestCode==PlayGame)
        {
            // If Android stopped the SDL Activity before its native runner began,
            // clear only that unused reservation. A running callback owns its slot.
            awaitingGame=false;
            string? error;
            lock(LaunchLock){if(launch?.Running==false)launch=null;error=launchError;launchError=null;}
            if(error is null){Finish();return;} // Leaving the game must not open it again.
            launchFailed=true;
            ShowSetup();
            Refresh(error);
            return;
        }
        if(requestCode==PickResources&&resultCode==Result.Ok&&data?.Data is {Scheme:"content"} uri)
            _=ImportResources(uri);
    }

    private async Task ImportResources(Android.Net.Uri uri)
    {
        if(importing is not null)return;
        lock(LaunchLock){if(launch is not null)return;}
        using var token=new CancellationTokenSource();
        importing=token;
        Refresh();
        string message;
        bool ready=false;
        try
        {
            var store=DataPath("game-assets");
            await Task.Run(async ()=>{
                using var input=ContentResolver?.OpenInputStream(uri)
                    ??throw new IOException("Resource document is not readable.");
                return await ContentImport.ImportAsync(input,store,token.Token);
            },token.Token);
            ready=true;
            message="资源已准备好。";
        }
        catch(System.OperationCanceledException){message="已取消导入。";}
        catch(InvalidDataException ex){message="导入失败："+ex.Message;}
        catch(Exception ex) when(ex is IOException or UnauthorizedAccessException or Java.Lang.SecurityException)
        {message="无法读取 ZIP 或保存资源。请检查文件和可用空间。";}
        finally{importing=null;}
        if(IsDestroyed||IsFinishing)return;
        if(ready)Play();else Refresh(message);
    }

    private void Play()
    {
        if(importing is not null)return;
        PendingGame? game=null;
        try
        {
            var content=ReadyContent();
            if(content is null){ShowSetup();Refresh("请先导入有效的 GL 资源 ZIP。");return;}
            var native=ApplicationInfo!.NativeLibraryDir!;
            game=new PendingGame(content,DataPath("lawn-save"),native);
            lock(LaunchLock)
            {
                if(launch is not null)return;
                EnsureResolvers(native);
                launch=game;
            }
            if(Register(Marshal.GetFunctionPointerForDelegate(Runner))!=1)
                throw new InvalidOperationException("Native SDL runner is busy.");
            awaitingGame=true;
            StartActivityForResult(new Intent().SetClassName(PackageName!,GameActivity),PlayGame);
            Refresh("正在启动 Vulkan…");
        }
        catch(Exception ex)
        {
            lock(LaunchLock){if(ReferenceEquals(launch,game)&&launch?.Running==false)launch=null;}
            awaitingGame=false;launchFailed=true;
            ShowSetup();
            Log.Error(Tag,"Launcher startup failed: "+ex.GetType().Name);
            Refresh("无法启动 Vulkan 游戏。请检查设备是否支持 Vulkan 1.1。");
        }
    }

    // The app loader resolves libraries by absolute path in its own APK install
    // location. SDL's Java Activity, not the resolver, loads SDL2 itself.
    private static void EnsureResolvers(string native)
    {
        if(registeredResolvers)return;
        NativeLibrary.SetDllImportResolver(typeof(LauncherActivity).Assembly,(name,asm,path)=>
        {
            if(name!="pvzvkmanagedhost")return 0;
            if(hostHandle==0)hostHandle=NativeLibrary.Load(Path.Combine(native,"libpvzvkmanagedhost.so"));
            return hostHandle;
        });
        NativeLibrary.SetDllImportResolver(typeof(Game).Assembly,(name,asm,path)=>
        {
            if(name!="mgruntime")return 0;
            if(graphicsHandle==0)graphicsHandle=NativeLibrary.Load(Path.Combine(native,"libmgruntime.so"));
            return graphicsHandle;
        });
        registeredResolvers=true;
    }

    private static int Run()
    {
        PendingGame game;
        lock(LaunchLock)
        {
            if(launch is null||launch.Running)return 2;
            game=launch;game.Running=true;
        }
        try
        {
            AndroidLawnEntry.Run(game.Content,game.Save,game.Native,(w,h)=>{
                var viewport=BoardGeometry.Fit(w,h,AndroidSurfaceSafeArea.Read());
                return new Microsoft.Xna.Framework.Rectangle(viewport.X,viewport.Y,viewport.Width,viewport.Height);
            },message=>Log.Info(Tag,message));
            return 0;
        }
        catch(Exception ex)
        {
            Log.Error(Tag,"Vulkan game failed: "+ex.GetType().Name);
            lock(LaunchLock)launchError="Vulkan 游戏未能继续运行。请检查资源 ZIP 与 Vulkan 1.1 支持。";
            return 6;
        }
        finally
        {
            lock(LaunchLock){if(ReferenceEquals(launch,game))launch=null;}
        }
    }
}
