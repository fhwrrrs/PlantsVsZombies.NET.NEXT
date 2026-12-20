using System;
using Microsoft.Xna.Framework;

namespace MonoGame.IMEHelper
{
    /// <summary>
    /// Integrate IME to DesktopGL(SDL2) platform.
    /// </summary>
    public class SdlIMEHandler : IMEHandler
    {
        public SdlIMEHandler(Game game, bool showDefaultIMEWindow = false) : base(game, showDefaultIMEWindow)
        {
        }

#if ANDROID_VULKAN_BRIDGE
        private bool _requested;
        private bool _reportedReady;
        public override bool Enabled
        {
            get => _requested && Sdl.IsTextInputActive() != 0;
            protected set => _requested = value;
        }
#else
        public override bool Enabled { get; protected set; }
#endif

        public override void PlatformInitialize()
        {
            GameInstance.Window.TextInput += Window_TextInput;
        }

        private void Window_TextInput(object sender, Microsoft.Xna.Framework.TextInputEventArgs e)
        {
            OnTextInput(new TextInputEventArgs(e.Character, e.Key));
        }

        public override void StartTextComposition()
        {
            if (Enabled)
                return;

#if ANDROID_VULKAN_BRIDGE
            if (!_reportedReady)
            {
                // Init/GetExport already succeeded when the delegate is obtained.
                var start = Sdl.StartTextInput;
                _reportedReady = true;
                Sexy.AndroidVulkanBridge.Reporter?.Invoke("LAWN_ANDROID_IME_SDL_ENTRYPOINTS_READY");
                start();
            }
            else Sdl.StartTextInput();
#else
            Sdl.StartTextInput();
#endif
            Enabled = true;
        }

        public override void StopTextComposition()
        {
#if ANDROID_VULKAN_BRIDGE
            if (!_requested) return;
#else
            if (!Enabled) return;
#endif

            Sdl.StopTextInput();
            Enabled = false;
        }

        public override void SetTextInputRect(ref Rectangle rect)
        {
            var sdlRect = new Sdl.Rectangle() { X = rect.X, Y = rect.Y, Width = rect.Width, Height = rect.Height };
            Sdl.SetTextInputRect(ref sdlRect);
        }
    }
}
