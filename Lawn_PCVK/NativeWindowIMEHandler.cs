using Microsoft.Xna.Framework;

namespace MonoGame.IMEHelper;

// MonoGame Native delivers committed text through GameWindow. Do not load a
// second SDL DLL or assume the legacy DesktopGL SDL2 window ABI.
internal sealed class NativeWindowIMEHandler(Game game) : IMEHandler(game, true)
{
    public override bool Enabled { get; protected set; }
    public override void PlatformInitialize() => GameInstance.Window.TextInput += Forward;
    private void Forward(object sender, Microsoft.Xna.Framework.TextInputEventArgs e)
    {
        if (!char.IsControl(e.Character))
            OnTextInput(new TextInputEventArgs(e.Character, e.Key));
    }
    public override void StartTextComposition() => Enabled = true;
    public override void StopTextComposition() => Enabled = false;
    // This DesktopVK package exposes committed text but no portable composition rectangle.
    public override void SetTextInputRect(ref Rectangle rect) { }
}
