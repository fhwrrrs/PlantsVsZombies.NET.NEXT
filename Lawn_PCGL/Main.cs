using System;
using System.Globalization;
using Lawn;
//using Microsoft.Phone.Info;
//using Microsoft.Phone.Shell;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.GamerServices;
using Microsoft.Xna.Framework.Graphics;
using Microsoft.Xna.Framework.Input;
using Microsoft.Xna.Framework.Input.Touch;
using System.Threading;
using System.Text.Json;
using System.IO;
using System.Collections.Generic;
#if ANDROID_VULKAN_BRIDGE
using Pvz.Astra.AndroidVk;
using Sexy.TodLib;
#endif

namespace Sexy
{
    public class Main : Game
    {
#if !ANDROID_VULKAN_BRIDGE
        private readonly DesktopWindowFocus desktopFocus = new();
        private bool resumeInput;
#endif
        public Main()
        {
            Main.SetupTileSchedule();
            Main.graphics = Graphics.GetNew(this);
            Main.SetLowMem();
            Main.graphics.IsFullScreen = false;
            Guide.SimulateTrialMode = false;
            Main.graphics.PreferredBackBufferWidth = 800;
            Main.graphics.PreferredBackBufferHeight = 480;
            GraphicsState.mGraphicsDeviceManager.SupportedOrientations = Constants.SupportedOrientations;
            GraphicsState.mGraphicsDeviceManager.DeviceCreated += new EventHandler<EventArgs>(graphics_DeviceCreated);
            GraphicsState.mGraphicsDeviceManager.DeviceReset += new EventHandler<EventArgs>(graphics_DeviceReset);
            GraphicsState.mGraphicsDeviceManager.PreparingDeviceSettings += new EventHandler<PreparingDeviceSettingsEventArgs>(mGraphicsDeviceManager_PreparingDeviceSettings);
            base.TargetElapsedTime = TimeSpan.FromSeconds(0.01);
#if !ANDROID_VULKAN_BRIDGE
            InactiveSleepTime = TargetElapsedTime;
#endif
            base.Exiting += new EventHandler<ExitingEventArgs>(Main_Exiting);
            Window.AllowUserResizing = true;
            base.Window.ClientSizeChanged += new EventHandler<EventArgs>(this.OnResize);
            //PhoneApplicationService.Current.UserIdleDetectionMode = 0;
            //PhoneApplicationService.Current.Launching += new EventHandler<LaunchingEventArgs>(this.Game_Launching);
            //PhoneApplicationService.Current.Activated += new EventHandler<ActivatedEventArgs>(this.Game_Activated);
            //PhoneApplicationService.Current.Closing += new EventHandler<ClosingEventArgs>(this.Current_Closing);
            //PhoneApplicationService.Current.Deactivated += new EventHandler<DeactivatedEventArgs>(this.Current_Deactivated);
            IsMouseVisible = true;
        }

        public void OnResize(object sender, EventArgs e)
        {
#if ANDROID_VULKAN_BRIDGE
            AndroidSyncBoard();
            return;
#else
            int DefaultW = Constants.BackBufferSize.Y;
            int DefaultH = Constants.BackBufferSize.X;
            Rectangle bounds = Window.ClientBounds;
#if PVZ_MACHINE_CONTROL
            // A minimized native surface can report zero dimensions. Keep
            // the last real logical viewport for legal internal board hits.
            if(Lawn.MachineControl.GameBridge.Instance?.BackgroundRunEnabled==true&&(bounds.Width<=0||bounds.Height<=0))return;
#endif
            if (GlobalStaticVars.gSexyAppBase != null)
            {
                GlobalStaticVars.gSexyAppBase.mScreenScales.Init(bounds.Width, bounds.Height, DefaultW, DefaultH);
                Graphics.Resized();
            }
            if (!Main.graphics.GraphicsDeviceManager.IsFullScreen && (!mGameConfig.mFullscreen! ?? true))
                mGameConfig.mScreenSize = new TPoint(bounds.Width, bounds.Height);
#endif
        }

        public Rectangle? _formerClientBounds = null;

        public void ToggleFullscreen()
        {
#if ANDROID_VULKAN_BRIDGE
            // Android owns window mode, not desktop alt-enter. Keep actual native extent.
            return;
#else
            if (!Main.graphics.GraphicsDeviceManager.IsFullScreen)
            {
                mGameConfig.mScreenSize = new TPoint(GlobalStaticVars.gSexyAppBase.mScreenScales.mWidth, GlobalStaticVars.gSexyAppBase.mScreenScales.mHeight);
                _formerClientBounds = Window.ClientBounds;
                int ww = Microsoft.Xna.Framework.Graphics.GraphicsAdapter.DefaultAdapter.CurrentDisplayMode.Width;
                int wh = Microsoft.Xna.Framework.Graphics.GraphicsAdapter.DefaultAdapter.CurrentDisplayMode.Height;
                Main.graphics.PreferredBackBufferWidth = ww;
                Main.graphics.PreferredBackBufferHeight = wh;
                GraphicsState.mGraphicsDeviceManager.ApplyChanges();
                Main.graphics.GraphicsDeviceManager.ToggleFullScreen();
                GlobalStaticVars.gSexyAppBase.mScreenScales.Init(ww, wh, Constants.BackBufferSize.Y, Constants.BackBufferSize.X);
                Graphics.Resized();
            }
            else
            {
                Main.graphics.GraphicsDeviceManager.ToggleFullScreen();
                int ww = SexyAppBase.XnaGame.mGameConfig.mScreenSize?.x ?? Constants.BackBufferSize.Y;
                int wh = SexyAppBase.XnaGame.mGameConfig.mScreenSize?.y ?? Constants.BackBufferSize.X;
                Main.graphics.PreferredBackBufferWidth = ww;
                Main.graphics.PreferredBackBufferHeight = wh;
                GraphicsState.mGraphicsDeviceManager.ApplyChanges();
                GlobalStaticVars.gSexyAppBase.mScreenScales.Init(ww, wh, Constants.BackBufferSize.Y, Constants.BackBufferSize.X);
                Graphics.Resized();
                Window.Position = new Point(_formerClientBounds?.X ?? GraphicsAdapter.DefaultAdapter.CurrentDisplayMode.Width / 2 - ww / 2,
                 _formerClientBounds?.Y ?? GraphicsAdapter.DefaultAdapter.CurrentDisplayMode.Height / 2 - wh / 2);
            }
            SexyAppBase.XnaGame.mGameConfig.mFullscreen = Main.graphics.GraphicsDeviceManager.IsFullScreen;
#endif
        }


        /*private void Current_Deactivated(object sender, DeactivatedEventArgs e)
        {
            GlobalStaticVars.gSexyAppBase.Tombstoned();
        }

        private void Current_Closing(object sender, ClosingEventArgs e)
        {
            PhoneApplicationService.Current.State.Clear();
        }

        private void Game_Activated(object sender, ActivatedEventArgs e)
        {
        }

        private void Game_Launching(object sender, LaunchingEventArgs e)
        {
            PhoneApplicationService.Current.State.Clear();
        }*/

        public static bool RunWhenLocked
        {
            get;
            //{
            //	return PhoneApplicationService.Current.ApplicationIdleDetectionMode == 1;
            //}
            set;
            //{
            //	try
            //	{
            //		PhoneApplicationService.Current.ApplicationIdleDetectionMode = (value ? 1 : 0);
            //	}
            //	catch
            //	{
            //	}
            //}
        }

        private static void SetupTileSchedule()
        {
        }

        private void mGraphicsDeviceManager_PreparingDeviceSettings(object sender, PreparingDeviceSettingsEventArgs e)
        {
#if ANDROID_VULKAN_BRIDGE
            // Switching to a reanimation/filter target and then back mid-frame
            // must not erase the earlier layers; Draw explicitly clears once.
            e.GraphicsDeviceInformation.PresentationParameters.RenderTargetUsage = RenderTargetUsage.PreserveContents;
#endif
        }

        private void graphics_DeviceReset(object sender, EventArgs e)
        {
        }

        private void graphics_DeviceCreated(object sender, EventArgs e)
        {
            base.GraphicsDevice.PresentationParameters.PresentationInterval = PresentInterval.Immediate;
        }

        private void Main_Exiting(object sender, ExitingEventArgs e)
        {
#if DESKTOP_VULKAN
            DesktopVulkanTextures.Shutdown();
#endif
            GlobalStaticVars.gSexyAppBase?.AppExit();
        }

        internal string FetchApplicationStoragePath()
        {
            return applicationStoragePath;
        }

#if LAWNMOD
        internal static string FetchIronPythonStdLib(Version version)
        {
            return $"./IronPython.StdLib.{version.Major}.{version.Minor}.{version.Build}.zip";
        }

        internal static void IronPythonConfigureWorkDir()
        {
        }
#endif

        protected override void Initialize()
        {
#if !ANDROID_VULKAN_BRIDGE && !DESKTOP_VULKAN
            DesktopGlVorbisCompatibility.Install();
#endif
            // Raw Content resources are relative to the installation, not the storage override.
            mResolvedStoragePath ??= DesktopStoragePath.Prepare(mGameConfig.mStoragePath, Directory.GetCurrentDirectory());
#if !ANDROID_VULKAN_BRIDGE
            Directory.SetCurrentDirectory(AppContext.BaseDirectory);
#endif
            base.Window.OrientationChanged += new EventHandler<EventArgs>(Window_OrientationChanged);
            Main.GamerServicesComp = new GamerServicesComponent(this);
            base.Components.Add(Main.GamerServicesComp);
            ReportAchievement.Initialise();
#if LAWNMOD
            LawnMod.IronPyInteractive.PyHub.CustRoot = AppDomain.CurrentDomain.BaseDirectory;
            bool enableScriptConsole = mGameConfig.mIronpythonEnabled ?? true;
#if PVZ_MACHINE_CONTROL
            enableScriptConsole &= !Lawn.MachineControl.GameBridge.ControlRun && !Lawn.MachineControl.LiveBridge.ControlRun;
#endif
            if (enableScriptConsole)
            {
                // The Linux port supports local mods without opening a network script console.
                if (OperatingSystem.IsLinux()) LawnMod.IronPyInteractive.PyHub.Initialize();
                else LawnMod.IronPyInteractive.Serve();
            }
            else 
            {
                LawnMod.IronPyInteractive.PyHub.Initialize(false);
            }
#endif
            base.Initialize();
            // Window initialization
#if ANDROID_VULKAN_BRIDGE
            AndroidSyncBoard();
#else
            var screenSize = mGameConfig.mScreenSize!;
            int ww = screenSize?.x ?? Constants.BackBufferSize.Y;
            int wh = screenSize?.y ?? Constants.BackBufferSize.X;
            if (mGameConfig.mFullscreen! ?? false)
            {
                Main.graphics.GraphicsDeviceManager.ToggleFullScreen();
                ww = GraphicsAdapter.DefaultAdapter.CurrentDisplayMode.Width;
                wh = GraphicsAdapter.DefaultAdapter.CurrentDisplayMode.Height;
            }
            GlobalStaticVars.gSexyAppBase.mScreenScales.Init(ww, wh, Constants.BackBufferSize.Y, Constants.BackBufferSize.X);
            Main.graphics.PreferredBackBufferWidth = ww;
            Main.graphics.PreferredBackBufferHeight = wh;
            GraphicsState.mGraphicsDeviceManager.ApplyChanges();
#endif
            //
            // IME Support
#if DESKTOP_VULKAN
            GlobalStaticVars.gSexyAppBase.mWidgetManager.mIMEHandler = new MonoGame.IMEHelper.NativeWindowIMEHandler(this);
#else
            GlobalStaticVars.gSexyAppBase.mWidgetManager.mIMEHandler = new MonoGame.IMEHelper.SdlIMEHandler(this);
#endif
#if ANDROID_VULKAN_BRIDGE
            Window.KeyDown += (_,e)=>_androidIme.Down(AndroidEditFocus(),e.Key);
            Window.KeyUp += (_,e)=>_androidIme.Up(AndroidEditFocus(),e.Key);
            GlobalStaticVars.gSexyAppBase.mWidgetManager.mIMEHandler.TextInput += (_,e)=>
                _androidIme.Text(AndroidEditFocus(),e.Character);
#else
            GlobalStaticVars.gSexyAppBase.mWidgetManager.mIMEHandler.TextInput += (s, e) =>
            {
#if !DESKTOP_VULKAN
                Debug.OutputDebug<string>(String.Format("input:{0}", e.Character));
#endif
                if(IsActive) GlobalStaticVars.gSexyAppBase.mWidgetManager.KeyChar(new SexyChar(e.Character));
            };
#endif

        }

        protected override void OnExiting(object sender, ExitingEventArgs args)
        {
            if (GlobalStaticVars.gLawnApp is LawnApp app && !app.PrepareBoardSaveForWindowExit())
            {
                args.Cancel = true;
                return;
            }
#if LAWNMOD
            LawnMod.IronPyInteractive.Stop();
#endif
            SaveGameConfiguration();
            base.OnExiting(sender, args);
        }

        private void SaveGameConfiguration()
        {
            if (mStorageOverrideFromCommandLine)
                return; // Isolated CLI runs must not persist a profile/path to the normal config.
            if (mGameConfig.mCustomConfigPath is not null)
                SyncGameConfigFromJson(mGameConfig - new LawnGameConfig() { mCustomConfigPath = "" },
                    mResolvedCustomConfigPath ?? Environment.ExpandEnvironmentVariables(mGameConfig.mCustomConfigPath), true);
            else
                SyncGameConfigFromJson(mGameConfig, Path.Join(AppDomain.CurrentDomain.BaseDirectory, "config.json"), true);
        }

        public class CustomNamingPolicy : JsonNamingPolicy
        {
            public override string ConvertName(string name)
            {
                if (string.IsNullOrEmpty(name))
                {
                    return name;
                }

                // Use StringBuilder for efficient string manipulation
                var snakeCaseBuilder = new System.Text.StringBuilder();

                // Check for "m" prefix followed by an uppercase letter
                int startIndex = 0;
                if (name.Length >= 2 && name[0] == 'm' && char.IsUpper(name[1]))
                {
                    startIndex = 1; // Skip the "m" prefix
                }

                bool previousWasUpper = false;
                for (int i = startIndex; i < name.Length; i++)
                {
                    char current = name[i];

                    if (char.IsUpper(current))
                    {
                        // Insert an underscore if it's not the first character and the previous character wasn't uppercase
                        if (i > startIndex && !previousWasUpper)
                        {
                            snakeCaseBuilder.Append('_');
                        }
                        snakeCaseBuilder.Append(char.ToLower(current));
                        previousWasUpper = true;
                    }
                    else
                    {
                        snakeCaseBuilder.Append(current);
                        previousWasUpper = false;
                    }
                }

                return snakeCaseBuilder.ToString();
            }
        }

        public LawnGameConfig SyncGameConfigFromJson(in LawnGameConfig config, string path, bool isWriting)
        {
            var options = new JsonSerializerOptions
            {
                //PropertyNameCaseInsensitive = true, // Allows matching regardless of case
                IncludeFields = true,
                PropertyNamingPolicy = new CustomNamingPolicy(),        // Uses exact property names as in class
                DefaultIgnoreCondition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull,
                WriteIndented = true,
                Converters =
                {
                    new System.Text.Json.Serialization.JsonStringEnumConverter(JsonNamingPolicy.CamelCase),
                },
                AllowTrailingCommas = true,
                ReadCommentHandling = JsonCommentHandling.Skip,
            };
            if (!isWriting)
            {
                string json;
                try
                {
                    json = File.ReadAllText(path);
                }
                catch (Exception)
                {
                    return new Lawn.LawnGameConfig();
                }
                return JsonSerializer.Deserialize<Lawn.LawnGameConfig>(json, options);
            }
            else
            {
                string json = JsonSerializer.Serialize<Lawn.LawnGameConfig>(config, options);
                try
                {
                    File.WriteAllText(path, json);
                }
                catch (Exception)
                {
                    return null;
                }
                return config;
            }
        }

#if DESKTOP_VULKAN
        private readonly DesktopVulkanStartup desktopStartup = new();
        internal void DeferDesktopVulkanStartup(SexyAppBase app) => desktopStartup.Request(app);
        protected override void EndDraw()
        {
            long start=Lawn.MachineControl.ExactPerf.Start();
            try{base.EndDraw();}
            finally{Lawn.MachineControl.ExactPerf.End("endDraw",start,GlobalStaticVars.gLawnApp?.mBoard?.mMainCounter??-1);}
#if PVZ_MACHINE_CONTROL
            ObserveOwnedPresent();
#endif
            if (!desktopStartup.Presented)
            {
                desktopStartup.Presented = true;
            }
        }
#elif ANDROID_VULKAN_BRIDGE
        protected override void EndDraw()
        {
            base.EndDraw();
            AndroidVulkanBridge.AfterPresent();
        }
#endif

#if PVZ_MACHINE_CONTROL && !DESKTOP_VULKAN && !ANDROID_VULKAN_BRIDGE
        protected override void EndDraw()
        {
            long start=Lawn.MachineControl.ExactPerf.Start();
            try{base.EndDraw();}
            finally{Lawn.MachineControl.ExactPerf.End("endDraw",start,GlobalStaticVars.gLawnApp?.mBoard?.mMainCounter??-1);}
#if PVZ_MACHINE_CONTROL
            ObserveOwnedPresent();
#endif
        }
#endif
        protected override void LoadContent()
        {
#if DESKTOP_VULKAN
            DesktopVulkanTextures.Initialize();
#endif
            GraphicsState.Init();
            SetupForResolution();
            GlobalStaticVars.initialize(this);
            GlobalStaticVars.mGlobalContent.LoadSplashScreen();
            GlobalStaticVars.gSexyAppBase.StartLoadingThread();
        }

        protected override void UnloadContent()
        {
#if DESKTOP_VULKAN
            DesktopVulkanTextures.Shutdown();
#endif
            GlobalStaticVars.mGlobalContent.cleanUp();
        }

        protected override void BeginRun()
        {
            base.BeginRun();
        }

        public void CompensateForSlowUpdate()
        {
            //base.ResetElapsedTime();
        }

        public static bool LOW_MEMORY_DEVICE { get; private set; }

        public static bool DO_LOW_MEMORY_OPTIONS { get; private set; }

#if PVZ_MACHINE_CONTROL
        // QA subclasses that work after base.Update must not run setup or
        // inspect a half-prepared board on service-only outer callbacks.
        public bool ExactServiceOnly {get;private set;}
        private bool cooperativeScheduler,previousFixed,backgroundScheduler;
        private GameTime preparedFrameworkTime;
        private long nextNewFrame;
        private static readonly long framePeriod=Math.Max(1,System.Diagnostics.Stopwatch.Frequency/60);
        // Presentation may be throttled by the drawable/driver even when the
        // framework reports IsActive. Do not block each committed logic turn
        // on a swap that has repeatedly completed on a slower display clock.
        // We only adjust when to draw, never the native tick/lease clock.
        private long measureDrawStart,previousPresentEnd,slowPresentPeriod,probeAfter;
        private int backPressureSamples;
        private void ResetPresentPacing()
        {
            measureDrawStart=previousPresentEnd=slowPresentPeriod=probeAfter=0;
            backPressureSamples=0;
        }
        private void ObserveOwnedPresent()
        {
            if(measureDrawStart==0)return;
            long end=System.Diagnostics.Stopwatch.GetTimestamp();
            long span=end-measureDrawStart, interval=end-previousPresentEnd;
            measureDrawStart=0;
            if(slowPresentPeriod==0&&previousPresentEnd!=0){
                if(span>framePeriod/2&&interval>framePeriod*3/2&&interval<framePeriod*5){
                    if(++backPressureSamples>=3){
                        // Leave a little headroom for normal drawing time and
                        // quantization to the next fully committed native tick.
                        slowPresentPeriod=Math.Clamp(interval*9/10,framePeriod,framePeriod*4);
                        probeAfter=end+System.Diagnostics.Stopwatch.Frequency*2;
                    }
                }else backPressureSamples=0;
            }
            previousPresentEnd=end;
        }

        private void SetCooperativeScheduler(bool enable)
        {
            if(enable==cooperativeScheduler)return;
            if(enable){previousFixed=IsFixedTimeStep;IsFixedTimeStep=false;}
            else{IsFixedTimeStep=previousFixed;ResetElapsedTime();}
            cooperativeScheduler=enable; nextNewFrame=0; ResetPresentPacing();
        }
        protected override bool BeginDraw()
        {
            // nowop mutates the live board immediately. Never draw that
            // partially prepared board or count it as a new committed frame.
            var bridge=Lawn.MachineControl.GameBridge.Instance;
            if(ExactServiceOnly||bridge?.HasPreparedTick==true)return false;
#if !ANDROID_VULKAN_BRIDGE
            // Focus is an input property, not a presentation predicate. A visible
            // window keeps presenting completed frames while another app has focus.
            if(!desktopFocus.CanPresent(Window.Handle,IsActive))return false;
#endif
            if(!cooperativeScheduler)return base.BeginDraw();
            long now=System.Diagnostics.Stopwatch.GetTimestamp();
            if(now<nextNewFrame)return false;
            if(bridge?.BackgroundClaimed==true){
                if(slowPresentPeriod!=0){
                    if(now>=probeAfter){slowPresentPeriod=0;backPressureSamples=0;}
                    else if(now-previousPresentEnd<slowPresentPeriod)return false;
                }
                measureDrawStart=now;
            }
            if(!base.BeginDraw()){measureDrawStart=0;return false;}
            // Preserve phase instead of 10 ms logical quantization rounding
            // 60 Hz down to 50. Missed slots expire, they are never replayed.
            nextNewFrame=now+framePeriod-(nextNewFrame==0?0:(now-nextNewFrame)%framePeriod);
            return true;
        }
        private bool PhysicalHandoffRequested(LawnApp app)
        {
            if(Lawn.MachineControl.GameBridge.HasLocalCapture(app))return true;
            if(!IsActive)return false; // never poll another application's input
            var mouse=Mouse.GetState();
            return mouse.LeftButton==ButtonState.Pressed||mouse.RightButton==ButtonState.Pressed||
                mouse.MiddleButton==ButtonState.Pressed;
        }
        // Independent activation baseline: HandleInput skips loading and held
        // turns, so its previousMouseState is not reliable for ownership.
        // Only fresh client gestures in the active game count; a held click,
        // prior wheel total or key carried in from another window does not.
        private bool backgroundInputSampled;
        private MouseState backgroundMouse;
        private KeyboardState backgroundKeys;
        private GamePadState backgroundPad;
        private string BackgroundLocalInput()
        {
            if(!IsActive){backgroundInputSampled=false;return null;}
            var keys=Keyboard.GetState();
            var mouse=Mouse.GetState();
            var pad=GamePad.GetState(PlayerIndex.One);
            var bounds=Window.ClientBounds;
            bool inside=mouse.X>=0&&mouse.Y>=0&&mouse.X<bounds.Width&&mouse.Y<bounds.Height;
            bool Fresh(ButtonState now,ButtonState before)=>now==ButtonState.Pressed&&before==ButtonState.Released;
            string reason=null;
            if(backgroundInputSampled){
                if((keys.IsKeyDown(Keys.Space)&&backgroundKeys.IsKeyUp(Keys.Space))||
                   (keys.IsKeyDown(Keys.Escape)&&backgroundKeys.IsKeyUp(Keys.Escape))||
                   Fresh(pad.Buttons.Back,backgroundPad.Buttons.Back))reason="user-local-pause-or-menu";
                else if(inside&&(Fresh(mouse.LeftButton,backgroundMouse.LeftButton)||
                   Fresh(mouse.RightButton,backgroundMouse.RightButton)||
                   Fresh(mouse.MiddleButton,backgroundMouse.MiddleButton)))reason="user-local-client-button";
                else if(inside&&mouse.ScrollWheelValue!=backgroundMouse.ScrollWheelValue)reason="user-local-client-wheel";
            }else{
#if !ANDROID_VULKAN_BRIDGE
                // Align the ordinary input pipeline too, preventing a stale
                // input from being replayed as a WidgetManager capture.
                previousKeyboardState=keys;previousMouseState=mouse;previousGamepadState=pad;
                resumeInput=keys.GetPressedKeyCount()!=0||mouse.LeftButton==ButtonState.Pressed||
                    mouse.RightButton==ButtonState.Pressed||mouse.MiddleButton==ButtonState.Pressed||
                    pad.Buttons.Back==ButtonState.Pressed;
#endif
            }
            // Only a new contact, not a lingering/moved/released touch, takes
            // ownership. Touch state is reused by HandleInput on this update.
            backgroundTouch=TouchPanel.GetState();
            if(backgroundInputSampled&&reason==null)
                foreach(var contact in backgroundTouch.Value)
                    if(contact.State==TouchLocationState.Pressed){reason="user-local-touch";break;}
            backgroundInputSampled=true;
            backgroundMouse=mouse;backgroundKeys=keys;backgroundPad=pad;
            // Don't pass non-client mouse input to the ordinary widget path
            // while the dedicated background mode owns the run.
            if(!inside)previousMouseState=mouse;
            return reason;
        }
        private TouchCollection? backgroundTouch;
        private void SetBackgroundScheduler(bool enabled)
        {
            if(enabled==backgroundScheduler)return;
            backgroundScheduler=enabled;
            // MonoGame otherwise sleeps when inactive on every service-only
            // callback. Native cooperative timing remains the only 1x ceiling.
            InactiveSleepTime=enabled?TimeSpan.Zero:TargetElapsedTime;
        }
#endif
        protected override void Update(GameTime gameTime)
        {
#if PVZ_MACHINE_CONTROL
            ExactServiceOnly=false;
            var cooperative=Lawn.MachineControl.GameBridge.Instance;
            cooperative?.ObserveBackgroundFocus(IsActive);
            if(cooperative?.BackgroundRevoked==true&&GlobalStaticVars.gSexyAppBase is LawnApp revokedApp)cooperative.PollRevoked(revokedApp);
            SetBackgroundScheduler(cooperative?.BackgroundRunEnabled==true || Lawn.MachineControl.LiveBridge.Instance!=null);
#if !ANDROID_VULKAN_BRIDGE
            if(cooperative?.BackgroundClaimed==true&&IsActive&&resumeInput){
                // Held turns do not enter HandleInput. Establish the same
                // clean local baseline here before accepting a new gesture.
                previousKeyboardState=Keyboard.GetState();previousMouseState=Mouse.GetState();
                previousGamepadState=GamePad.GetState(PlayerIndex.One);
                resumeInput=previousKeyboardState.GetPressedKeyCount()!=0||
                    previousMouseState.LeftButton==ButtonState.Pressed||previousMouseState.RightButton==ButtonState.Pressed||
                    previousMouseState.MiddleButton==ButtonState.Pressed||previousGamepadState.Buttons.Back==ButtonState.Pressed;
            }
#endif
            backgroundTouch=null;
            var live=Lawn.MachineControl.LiveBridge.Instance;
            string localReason=(cooperative?.BackgroundRunEnabled==true || live!=null)?BackgroundLocalInput():null;
            if(live!=null && localReason!=null)live.HumanInput(localReason);
            if(cooperative?.BackgroundRunEnabled!=true && live==null)backgroundInputSampled=false;
            if(cooperative?.BackgroundRunEnabled==true&&GlobalStaticVars.gSexyAppBase is LawnApp userApp&&
                (localReason!=null||cooperative.BackgroundEngaged&&IsActive&&Lawn.MachineControl.GameBridge.HasLocalCapture(userApp))){
                cooperative.RevokeBackgroundOwner(userApp,localReason??"user-local-capture");
                preparedFrameworkTime=null;SetCooperativeScheduler(false);SetBackgroundScheduler(false);
            }
            if(cooperative?.HasPreparedTick==true&&GlobalStaticVars.gSexyAppBase is LawnApp heldApp){
                ExactServiceOnly=true;
                if((!IsActive&&!cooperative.BackgroundClaimed)||heldApp.WantsToExit){
                    cooperative.CancelPrepared("sync-focus-or-exit");
                    preparedFrameworkTime=null;SetCooperativeScheduler(false);
                    if(heldApp.WantsToExit)Exit();
                    return;
                }
                // Release the lease to the real input pipeline; do not synthesize
                // an event or clear previous keyboard/controller state.
                // Global mouse/keyboard/controller state is never consulted
                // while the owned game is inactive.
                if(IsActive&&!cooperative.BackgroundClaimed&&(Keyboard.GetState().IsKeyDown(Keys.Space)||Keyboard.GetState().IsKeyDown(Keys.Escape)||
                    GamePad.GetState(PlayerIndex.One).Buttons.Back==ButtonState.Pressed)){
                    cooperative.CancelPrepared("user-pause-or-menu");
                    preparedFrameworkTime=null;SetCooperativeScheduler(false);return;
                }
                var outcome=cooperative.PumpHeldRequests(heldApp,
                    cooperative.BackgroundClaimed?Lawn.MachineControl.GameBridge.HasLocalCapture(heldApp):PhysicalHandoffRequested(heldApp));
                if(outcome==Lawn.MachineControl.CooperativeTick.Outcome.Wait){
                    // Yield this MonoGame callback. A bounded event sleep avoids
                    // spinning on an empty pipe in uncapped/software renderers.
                    cooperative.WaitForCooperativeInput();
                    return;
                }
                if(outcome==Lawn.MachineControl.CooperativeTick.Outcome.Commit){
#if DESKTOP_VULKAN
                    bool marked=DesktopTemporalRenderer.BeginSimulation(base.GraphicsDevice,heldApp,IsActive);
                    try{heldApp.CommitPreparedMachineTick();}
                    finally{if(marked)DesktopTemporalRenderer.EndSimulation(base.GraphicsDevice);}
#else
                    heldApp.CommitPreparedMachineTick();
#endif
                    ExactServiceOnly=false;
                    FinishFrameworkUpdate(preparedFrameworkTime);
                }
                preparedFrameworkTime=null;
                SetCooperativeScheduler(cooperative.HasCooperativeLease);
                return;
            }
            SetCooperativeScheduler(cooperative?.HasCooperativeLease==true);
#endif
#if ANDROID_VULKAN_BRIDGE
            AndroidVulkanBridge.DrainReadyGraphics();
#elif DESKTOP_VULKAN
            // Loading workers may publish images before the first active focus event.
            DesktopVulkanTextures.Drain();
            if (OperatingSystem.IsWindows()) desktopStartup.RunIfReady();
#endif
#if ANDROID_VULKAN_BRIDGE
            if (!IsActive) return;
#else
            if (IsActive && !desktopFocus.Identified) desktopFocus.Identify();
            if (!IsActive && !desktopFocus.CanAdvance()
#if PVZ_MACHINE_CONTROL
                && cooperative?.BackgroundRunEnabled!=true && Lawn.MachineControl.LiveBridge.Instance==null
#endif
                ) return;
#endif
            if (GlobalStaticVars.gSexyAppBase.WantsToExit)
            {
                base.Exit();
            }
#if ANDROID_VULKAN_BRIDGE
            var wm=GlobalStaticVars.gSexyAppBase.mWidgetManager;
            _androidIme.Drain(AndroidEditFocus,c=>wm.KeyChar(new SexyChar(c)),
                k=>wm.KeyDown((KeyCode)k),k=>wm.KeyUp((KeyCode)k),
                k=>{int i=(int)k;if(i>=0&&i<wm.mKeyDown.Length)wm.mKeyDown[i]=false;});
#endif
#if ANDROID_VULKAN_BRIDGE
            HandleInput(gameTime);
#else
            if (IsActive)
            {
                // A key held while returning to the game is not a fresh key-down.
                if (resumeInput) {
                    previousKeyboardState=Keyboard.GetState();
                    previousMouseState=Mouse.GetState();
                    previousGamepadState=GamePad.GetState(PlayerIndex.One);
                    resumeInput=previousKeyboardState.GetPressedKeyCount()!=0 ||
                        previousMouseState.LeftButton==ButtonState.Pressed || previousMouseState.RightButton==ButtonState.Pressed ||
                        previousMouseState.MiddleButton==ButtonState.Pressed ||
                        previousGamepadState.Buttons.Back==ButtonState.Pressed;
                }
                else HandleInput(gameTime);
            }
#endif
#if ANDROID_VULKAN_BRIDGE
            _androidIme.EndPoll();
#endif
#if DESKTOP_VULKAN
            temporalRenderer?.UpdatePresentationPolicy(GlobalStaticVars.gSexyAppBase as LawnApp);
            bool markSimulation=
#if PVZ_MACHINE_CONTROL
                cooperative?.HasCooperativeLease!=true&&
#endif
                DesktopTemporalRenderer.BeginSimulation(base.GraphicsDevice,GlobalStaticVars.gSexyAppBase as LawnApp,IsActive);
            try{GlobalStaticVars.gSexyAppBase.UpdateApp();}
            finally{if(markSimulation)DesktopTemporalRenderer.EndSimulation(base.GraphicsDevice);}
#else
            GlobalStaticVars.gSexyAppBase.UpdateApp();
#endif
#if PVZ_MACHINE_CONTROL
            if(cooperative?.HasPreparedTick==true){
                ExactServiceOnly=true;
                // MonoGame reuses GameTime. Give components the original unit
                // and do not invoke them on service-only callbacks.
                preparedFrameworkTime=new GameTime(gameTime.TotalGameTime,TargetElapsedTime,gameTime.IsRunningSlowly);
                SetCooperativeScheduler(true);
                return;
            }
#endif
            FinishFrameworkUpdate(gameTime);
        }

        private void FinishFrameworkUpdate(GameTime gameTime)
        {
            if (!Main.trialModeChecked)
            {
                Main.trialModeChecked = true;
                bool flag = Main.trialModeCachedValue;
                Main.SetLowMem();
                Main.trialModeCachedValue = Guide.IsTrialMode;
                if (flag != Main.trialModeCachedValue && flag)
                {
                    LeftTrialMode();
                }
            }
            try
            {
                base.Update(gameTime);
            }
            catch (GameUpdateRequiredException)
            {
                GlobalStaticVars.gSexyAppBase.ShowUpdateRequiredMessage();
            }
        }

        private static void SetLowMem()
        {
            //object obj;
            //DeviceExtendedProperties.TryGetValue("DeviceTotalMemory", ref obj);
            Main.DO_LOW_MEMORY_OPTIONS = false;//(Main.LOW_MEMORY_DEVICE = ((long)obj / 1024L / 1024L <= 256L));
            Main.LOW_MEMORY_DEVICE = false;
        }

        private void LeftTrialMode()
        {
            if (GlobalStaticVars.gSexyAppBase != null)
            {
                GlobalStaticVars.gSexyAppBase.LeftTrialMode();
            }
            Window_OrientationChanged(null, null);
        }

        public static void SuppressNextDraw()
        {
            Main.wantToSuppressDraw = true;
        }

        public static SignedInGamer GetGamer()
        {
            if (Gamer.SignedInGamers.Count == 0)
            {
                return null;
            }
            return Gamer.SignedInGamers[PlayerIndex.One];
        }

        public static void NeedToSetUpOrientationMatrix(UI_ORIENTATION orientation)
        {
            Main.orientationUsed = orientation;
            Main.newOrientation = true;
        }

        private static void SetupOrientationMatrix(UI_ORIENTATION orientation)
        {
            Main.newOrientation = false;
        }

        private void Window_OrientationChanged(object sender, EventArgs e)
        {
            SetupInterfaceOrientation();
        }

        private void SetupInterfaceOrientation()
        {
            if (GlobalStaticVars.gSexyAppBase != null)
            {
                if (base.Window.CurrentOrientation == DisplayOrientation.LandscapeLeft || base.Window.CurrentOrientation == DisplayOrientation.LandscapeRight)
                {
                    GlobalStaticVars.gSexyAppBase.InterfaceOrientationChanged(UI_ORIENTATION.UI_ORIENTATION_LANDSCAPE_LEFT);
                    return;
                }
                GlobalStaticVars.gSexyAppBase.InterfaceOrientationChanged(UI_ORIENTATION.UI_ORIENTATION_PORTRAIT);
            }
        }

#if DESKTOP_VULKAN
        private DesktopTemporalRenderer temporalRenderer;
        protected override void Dispose(bool disposing)
        {
            if(disposing)temporalRenderer?.Dispose();
            base.Dispose(disposing);
        }
#endif
        protected override void Draw(GameTime gameTime)
        {
#if PVZ_MACHINE_CONTROL
            long drawStart=Lawn.MachineControl.ExactPerf.Start();
#endif
#if ANDROID_VULKAN_BRIDGE
            AndroidSyncBoard();
#endif
            if (Main.newOrientation)
            {
                Main.SetupOrientationMatrix(Main.orientationUsed);
            }
            lock (ResourceManager.DrawLocker)
            {
                base.GraphicsDevice.Clear(Color.Black);
#if ANDROID_VULKAN_BRIDGE
                // Clear covers the full swapchain; the scene only owns its safe rectangle.
                AndroidVulkanBridge.BindScene(base.GraphicsDevice);
                if (AndroidVulkanBridge.Scene.CanDraw)
                    GlobalStaticVars.gSexyAppBase.DrawGame(gameTime);
#elif DESKTOP_VULKAN
                if (OperatingSystem.IsWindows() && GlobalStaticVars.gSexyAppBase is LawnApp app)
                {
                    temporalRenderer ??= new DesktopTemporalRenderer(base.GraphicsDevice,this);
                    if (!temporalRenderer.TryDraw(app,gameTime))
                        app.DrawGame(gameTime);
                }
                else GlobalStaticVars.gSexyAppBase.DrawGame(gameTime);
#else
                GlobalStaticVars.gSexyAppBase.DrawGame(gameTime);
#endif
                base.Draw(gameTime);
            }
#if PVZ_MACHINE_CONTROL
            Lawn.MachineControl.ExactPerf.End("draw",drawStart,GlobalStaticVars.gLawnApp?.mBoard?.mMainCounter??-1);
#endif
        }

#if ANDROID_VULKAN_BRIDGE
        private bool _androidCaptured;
        private readonly AndroidImeDispatch<EditWidget,Keys> _androidIme =
            new(k => k is Keys.Back or Keys.Delete or Keys.Enter or Keys.Left or Keys.Right or Keys.Home or Keys.End);
        private EditWidget AndroidEditFocus()
        {
            var wm=GlobalStaticVars.gSexyAppBase?.mWidgetManager;
            return wm!=null && ReferenceEquals(wm.mFocusWidget,wm.mIMEHotWidget) ? wm.mIMEHotWidget as EditWidget : null;
        }
        private void AndroidSyncBoard(){
            if(GraphicsDevice==null||GlobalStaticVars.gSexyAppBase==null||AndroidVulkanBridge.viewport==null)return;
            var pp=GraphicsDevice.PresentationParameters;
            var old = AndroidVulkanBridge.Scene;
            var next = new AndroidSceneViewport(AndroidVulkanBridge.viewport(pp.BackBufferWidth, pp.BackBufferHeight),
                pp.BackBufferWidth, pp.BackBufferHeight);
            if (next.Board == old.Board && next.BackBuffer == old.BackBuffer) return;
            AndroidVulkanBridge.Scene = next;
            if (!next.CanDraw) return;
            // Layout callers still see physical geometry; actual drawing and hit testing
            // use Scene, rather than re-deriving position from the backbuffer dimensions.
            ScreenScales scale=GlobalStaticVars.gSexyAppBase.mScreenScales;
            scale.mWidth=next.BackBuffer.X;scale.mHeight=next.BackBuffer.Y;
            scale.mTransX=next.Board.X;scale.mTransY=next.Board.Y;scale.mScaleFactor=next.Scale;
            var b=next.Board;
            AndroidVulkanBridge.Reporter?.Invoke($"LAWN_VIEWPORT back={pp.BackBufferWidth}x{pp.BackBufferHeight} board={b.X},{b.Y},{b.Width},{b.Height} scene_scissor=on");
        }

        private void AndroidTouchInput(GameTime time,MouseState state){
            Point window=Window.ClientBounds.Size;
            var scene=AndroidVulkanBridge.Scene;
            var pos=scene.Touch(state.Position,window,out bool inBoard);
            var prev=scene.Touch(previousMouseState.Position,window,out _);
            var touch=new _Touch{location=new CGPoint(pos.X,pos.Y),previousLocation=new CGPoint(prev.X,prev.Y),
                timestamp=time.TotalGameTime.TotalSeconds};
            if(state.LeftButton==ButtonState.Pressed&&previousMouseState.LeftButton==ButtonState.Released&&inBoard){
                _androidCaptured=true;
                GlobalStaticVars.gSexyAppBase.TouchBegan(touch);
            }
            else if(previousMouseState.LeftButton==ButtonState.Pressed&&state.LeftButton==ButtonState.Released&&_androidCaptured){
                _androidCaptured=false;
                GlobalStaticVars.gSexyAppBase.TouchEnded(touch);
            }
            else if(_androidCaptured&&state.Position!=previousMouseState.Position)
                GlobalStaticVars.gSexyAppBase.TouchMoved(touch);
        }
#endif

        public void HandleInput(GameTime gameTime)
        {
            if (LoadingScreen.IsLoading)
            {
                return;
            }
            MouseState msstate = Mouse.GetState();
            _Touch mstouch = default(_Touch);
            //mstouch.location = new CGPoint(msstate.Position.X, msstate.Position.Y);
#if ANDROID_VULKAN_BRIDGE
            AndroidTouchInput(gameTime,msstate);
#else
            ScreenScales s = GlobalStaticVars.gSexyAppBase.mScreenScales;
#if DESKTOP_VULKAN
            CGPoint MapPointer(float x, float y, bool touch = false)
            {
                if (temporalRenderer?.MappingActive == true)
                {
                    var pp = GraphicsDevice.PresentationParameters;
                    var bounds = Window.ClientBounds;
                    var mapped = AdaptiveSrLayout.ClientToFramebuffer(x, y,
                        touch ? TouchPanel.DisplayWidth : bounds.Width,
                        touch ? TouchPanel.DisplayHeight : bounds.Height,
                        pp.BackBufferWidth, pp.BackBufferHeight);
                    x = mapped.X; y = mapped.Y;
                }
                return s.InvMapTouch(new CGPoint(x, y));
            }
            mstouch.location = MapPointer(msstate.Position.X, msstate.Position.Y);
#else
            mstouch.location = s.InvMapTouch(new CGPoint(msstate.Position.X, msstate.Position.Y));
#endif
            if (msstate.LeftButton == ButtonState.Pressed && previousMouseState.LeftButton == ButtonState.Released)
            {
                GlobalStaticVars.gSexyAppBase.mWidgetManager.MouseDown((int)mstouch.location.x, (int)mstouch.location.y, 1);
            }
            else if (msstate.LeftButton == ButtonState.Released && previousMouseState.LeftButton == ButtonState.Pressed)
            {
                GlobalStaticVars.gSexyAppBase.mWidgetManager.MouseUp((int)mstouch.location.x, (int)mstouch.location.y, 1);
            }
            if (msstate.RightButton == ButtonState.Pressed && previousMouseState.RightButton == ButtonState.Released)
            {
                GlobalStaticVars.gSexyAppBase.mWidgetManager.MouseDown((int)mstouch.location.x, (int)mstouch.location.y, -1);
            }
            else if (msstate.RightButton == ButtonState.Released && previousMouseState.RightButton == ButtonState.Pressed)
            {
                GlobalStaticVars.gSexyAppBase.mWidgetManager.MouseUp((int)mstouch.location.x, (int)mstouch.location.y, -1);
            }
            if (msstate.ScrollWheelValue != previousMouseState.ScrollWheelValue)
            {
                GlobalStaticVars.gSexyAppBase.mWidgetManager.MouseWheel(msstate.ScrollWheelValue - previousMouseState.ScrollWheelValue);
            }

            if (previousMouseState.Position != msstate.Position)
            {
                GlobalStaticVars.gSexyAppBase.mWidgetManager.MouseMove((int)mstouch.location.x, (int)mstouch.location.y);
            }



            GamePadState state = GamePad.GetState(PlayerIndex.One);
            if (state.Buttons.Back == ButtonState.Pressed && previousGamepadState.Buttons.Back == ButtonState.Released)
            {
                GlobalStaticVars.gSexyAppBase.BackButtonPress();
            }
            TouchCollection state2 =
#if PVZ_MACHINE_CONTROL
                backgroundTouch ??
#endif
                TouchPanel.GetState();
            bool flag = false;
            foreach (TouchLocation touchLocation in state2)
            {
                _Touch touch = default(_Touch);
                //touch.location.mX = touchLocation.Position.X;
                //touch.location.mY = touchLocation.Position.Y;
#if DESKTOP_VULKAN
                touch.location = MapPointer(touchLocation.Position.X, touchLocation.Position.Y, true);
#else
                touch.location.mX = s.InvMapTouchX(touchLocation.Position.X);
                touch.location.mY = s.InvMapTouchY(touchLocation.Position.Y);
#endif
                TouchLocation touchLocation2;
                if (touchLocation.TryGetPreviousLocation(out touchLocation2))
                {
#if DESKTOP_VULKAN
                    touch.previousLocation = MapPointer(touchLocation2.Position.X, touchLocation2.Position.Y, true);
#else
                    touch.previousLocation = s.InvMapTouch(new CGPoint(touchLocation2.Position.X, touchLocation2.Position.Y));
#endif
                }
                else
                {
                    touch.previousLocation = touch.location;
                }
                touch.timestamp = gameTime.TotalGameTime.TotalSeconds;
                if (touchLocation.State == TouchLocationState.Pressed && !flag)
                {
                    GlobalStaticVars.gSexyAppBase.TouchBegan(touch);
                    flag = true;
                }
                else if (touchLocation.State == TouchLocationState.Moved)
                {
                    GlobalStaticVars.gSexyAppBase.TouchMoved(touch);
                }
                else if (touchLocation.State == TouchLocationState.Released)
                {
                    GlobalStaticVars.gSexyAppBase.TouchEnded(touch);
                }
                else if (touchLocation.State == TouchLocationState.Invalid)
                {
                    GlobalStaticVars.gSexyAppBase.TouchesCanceled();
                }
            }

#endif
#if ANDROID_VULKAN_BRIDGE
            GamePadState state=GamePad.GetState(PlayerIndex.One);
            if(state.Buttons.Back==ButtonState.Pressed&&previousGamepadState.Buttons.Back==ButtonState.Released)
                GlobalStaticVars.gSexyAppBase.BackButtonPress();
#endif
            List<string> keynames = new List<string>();
            KeyboardState keys = Keyboard.GetState();
            foreach (Keys it in keys.GetPressedKeys())
            {
#if ANDROID_VULKAN_BRIDGE
                if (!_androidIme.ShouldPoll(AndroidEditFocus(),it)) continue;
#endif
                if (previousKeyboardState.IsKeyUp(it))
                {
#if PVZ_MACHINE_CONTROL
                    Lawn.MachineControl.LiveBridge.Instance?.HumanInput();
#endif
                    GlobalStaticVars.gSexyAppBase.mWidgetManager.KeyDown((KeyCode)it);
                    keynames.Add(it.ToString());
                }
            }
            foreach (Keys it in previousKeyboardState.GetPressedKeys())
            {
#if ANDROID_VULKAN_BRIDGE
                if (!_androidIme.ShouldPoll(AndroidEditFocus(),it)) continue;
#endif
                if (keys.IsKeyUp(it))
                {
                    GlobalStaticVars.gSexyAppBase.mWidgetManager.KeyUp((KeyCode)it);
                }
            }

            previousGamepadState = state;
            previousMouseState = msstate;
            previousKeyboardState = keys;
        }

        protected override void OnActivated(object sender, EventArgs args)
        {
#if !ANDROID_VULKAN_BRIDGE
            desktopFocus.Identify();
#if PVZ_MACHINE_CONTROL
            Lawn.MachineControl.GameBridge.Instance?.DesktopRegainedFocus();
#endif
#endif
            Main.trialModeChecked = false;
            if (GlobalStaticVars.gSexyAppBase != null)
            {
                GlobalStaticVars.gSexyAppBase.GotFocus();
                if (!GlobalStaticVars.gSexyAppBase.mMusicInterface.isStopped)
                {
                    GlobalStaticVars.gSexyAppBase.mMusicInterface.ResumeMusic();
                }
            }
            base.OnActivated(sender, args);
        }

        protected override void OnDeactivated(object sender, EventArgs args)
        {
#if PVZ_MACHINE_CONTROL
            var bridge=Lawn.MachineControl.GameBridge.Instance;
            backgroundInputSampled=false;
            if(bridge?.BackgroundRunEnabled!=true){
                bridge?.CancelPrepared("sync-focus-lost");
                preparedFrameworkTime=null;SetCooperativeScheduler(false);
            }
#endif
#if ANDROID_VULKAN_BRIDGE
            _androidCaptured=false;
            _androidIme.Reset();
            if(GlobalStaticVars.gSexyAppBase==null){base.OnDeactivated(sender,args);return;}
            GlobalStaticVars.gSexyAppBase.mWidgetManager.mIMEHandler?.StopTextComposition();
#elif DESKTOP_VULKAN
            if (GlobalStaticVars.gSexyAppBase is null)
            {
                base.OnDeactivated(sender, args);
                return;
            }
#endif
#if ANDROID_VULKAN_BRIDGE
            GlobalStaticVars.gSexyAppBase.LostFocus();
#else
            resumeInput=true;
            if (GlobalStaticVars.gSexyAppBase is not LawnApp desktopApp) {base.OnDeactivated(sender,args);return;}
#if PVZ_MACHINE_CONTROL
            bridge?.DesktopLostFocus(desktopApp);
            if(bridge?.BackgroundRevoked==true){preparedFrameworkTime=null;SetCooperativeScheduler(false);SetBackgroundScheduler(false);}
#endif
            desktopApp.DesktopLostWindowFocus(
#if PVZ_MACHINE_CONTROL
                bridge==null||bridge.BackgroundRevoked
#else
                true
#endif
            );
#endif
            if (!GlobalStaticVars.gSexyAppBase.mMusicInterface.isStopped)
            {
                GlobalStaticVars.gSexyAppBase.mMusicInterface.PauseMusic();
            }
            // A claimed background session is not application suspension;
            // never save a half-prepared tick just because another window was selected.
#if PVZ_MACHINE_CONTROL
            if(bridge?.BackgroundRunEnabled!=true)
#endif
                GlobalStaticVars.gSexyAppBase.AppEnteredBackground();
            base.OnDeactivated(sender, args);
        }

        public static bool IsInTrialMode
        {
            get
            {
                return Main.trialModeCachedValue;
            }
        }

        private void GameSpecificCheatInputCheck()
        {
        }

        private void SetupForResolution()
        {
            Strings.Culture = CultureInfo.CurrentCulture;
            if (Strings.Culture.TwoLetterISOLanguageName == "fr")
            {
                Constants.Language = Constants.LanguageIndex.fr;
            }
            else if (Strings.Culture.TwoLetterISOLanguageName == "de")
            {
                Constants.Language = Constants.LanguageIndex.de;
            }
            else if (Strings.Culture.TwoLetterISOLanguageName == "es")
            {
                Constants.Language = Constants.LanguageIndex.es;
            }
            else if (Strings.Culture.TwoLetterISOLanguageName == "it")
            {
                Constants.Language = Constants.LanguageIndex.it;
            }
            else if (Strings.Culture.TwoLetterISOLanguageName == "zh")
            {
                Constants.Language = Constants.LanguageIndex.zh_cn;
            }
            else
            {
                Constants.Language = Constants.LanguageIndex.en;
            }
            // overrides language by explicit config
            if (mGameConfig.mLocale != null)
            {
                Constants.Language = mGameConfig.mLocale.Value;
            }
#if DESKTOP_VULKAN
            // An English GL pack is usable on a Chinese desktop even if it has no zh_cn art.
            Constants.Language = Enum.Parse<Constants.LanguageIndex>(ReleaseStartupMessage.InstalledLocale(
                Path.Combine(AppContext.BaseDirectory, "Content"), Constants.Language.ToString()));
#endif
            //if ((Main.graphics.GraphicsDevice.PresentationParameters.BackBufferWidth == 480 && Main.graphics.GraphicsDevice.PresentationParameters.BackBufferHeight == 800) || (Main.graphics.GraphicsDevice.PresentationParameters.BackBufferWidth == 800 && Main.graphics.GraphicsDevice.PresentationParameters.BackBufferHeight == 480))
            //{
            AtlasResources.mAtlasResources = new AtlasResources_480x800();
                Constants.Load480x800();
                return;
            //}
            throw new Exception("Unsupported Resolution");
        }

        private static SexyTransform2D orientationTransform;

        private static UI_ORIENTATION orientationUsed;

        private static bool newOrientation;

        public static GamerServicesComponent GamerServicesComp;

        public static bool trialModeChecked = false;

        private static bool trialModeCachedValue = true;

        internal static Graphics graphics;

        private int mFrameCnt;

        private static bool startedProfiler;

        private static bool wantToSuppressDraw;

        private GamePadState previousGamepadState = default(GamePadState);
        private MouseState previousMouseState = default(MouseState);
        private KeyboardState previousKeyboardState;
        internal string mResolvedStoragePath;
        internal string mResolvedCustomConfigPath;
        internal bool mStorageOverrideFromCommandLine;
        public string applicationStoragePath => mResolvedStoragePath ?? AppContext.BaseDirectory;

        public int ironPythonPort => mGameConfig.mIronpythonPort ?? 8080;

        public LawnGameConfig mGameConfig;
    }
}
