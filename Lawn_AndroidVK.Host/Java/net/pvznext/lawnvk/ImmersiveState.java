package net.pvznext.lawnvk;

// Lifecycle and keyboard policy only. Never react to a bar visibility
// notification by immediately making the user's transient swipe ineffective.
final class ImmersiveState {
    private boolean armed=true,imeVisible;
    void request() { armed=true; }
    void observeIme(boolean visible,boolean animating) {
        if (animating) return;
        if (imeVisible && !visible) armed=true;
        imeVisible=visible;
    }
    boolean claim(boolean resumed,boolean focused,boolean inMultiWindow,boolean haveInsets,
                  boolean currentImeVisible,boolean imeAnimating) {
        if (!armed||!resumed||!focused||inMultiWindow||!haveInsets||currentImeVisible||imeAnimating)
            return false;
        armed=false;
        return true;
    }
}
