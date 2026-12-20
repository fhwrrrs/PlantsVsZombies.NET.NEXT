package net.pvznext.lawnvk;

final class SurfaceVisibleArea {
    private SurfaceVisibleArea() {}
    // System bars and the keyboard can occlude the same pixels.
    static int safeSide(int visibleBar,int cutout,int keyboard){
        return Math.max(visibleBar,Math.max(cutout,keyboard));
    }
    private static int clamp(int x,int maximum){return Math.max(0,Math.min(x,maximum));}
    // All positions share the physical screen coordinate origin. A view that
    // Android already resized to the usable bounds has no second inset.
    static int[] overlap(int x,int y,int w,int h,int usableLeft,int usableTop,int usableRight,int usableBottom) {
        return new int[] {
            clamp(usableLeft-x,w),clamp(usableTop-y,h),
            clamp(x+w-usableRight,w),clamp(y+h-usableBottom,h)
        };
    }
}
