package org.libsdl.app;

// SDL owns the surface/events, but its window style command is desktop-style
// and writes FLAG_FULLSCREEN (which disables resize for the IME). Only this
// game activity owns its window policy; never intercept other SDL commands.
public class PvzWindowPolicyActivity extends SDLActivity {
    @Override boolean sendCommand(int command,Object data) {
        return command == COMMAND_CHANGE_WINDOW_STYLE || super.sendCommand(command,data);
    }
}
