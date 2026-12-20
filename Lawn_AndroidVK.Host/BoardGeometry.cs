namespace Pvz.Next.AndroidVk.Host;

// Presentation geometry independent of content and game rules.
internal static class BoardGeometry
{
    internal const int BoardWidth=800,BoardHeight=480;
    internal readonly record struct SafeArea(int Width,int Height,int Left,int Top,int Right,int Bottom);
    internal readonly record struct Rect(int X,int Y,int Width,int Height);
    private static int Inset(int margin,int units,int pixels) =>
        units>0&&pixels>0?(int)(((long)Math.Clamp(margin,0,units)*pixels+units-1)/units):0;

    internal static Rect Fit(int width,int height,SafeArea area){
        if(width<=0||height<=0)return default;
        int left=Inset(area.Left,area.Width,width),right=Inset(area.Right,area.Width,width);
        int top=Inset(area.Top,area.Height,height),bottom=Inset(area.Bottom,area.Height,height);
        int usableWidth=width-left-right,usableHeight=height-top-bottom;
        int scale=Math.Min(usableWidth/5,usableHeight/3);
        if(scale<=0)return default;
        // 800:480=5:3. Use an integral 5:3 rectangle, so the two scales match exactly.
        int w=5*scale,h=3*scale;
        return new Rect(left+(usableWidth-w)/2,top+(usableHeight-h)/2,w,h);
    }

    internal static bool TryMap(int x,int y,int winWidth,int winHeight,int physicalWidth,int physicalHeight,
        Rect board,out int boardX,out int boardY){
        boardX=boardY=0;
        if(winWidth<=0||winHeight<=0||physicalWidth<=0||physicalHeight<=0||
           board.Width<=0||board.Height<=0||x<0||y<0||x>=winWidth||y>=winHeight)return false;
        double px=(x+.5)*physicalWidth/winWidth-board.X;
        double py=(y+.5)*physicalHeight/winHeight-board.Y;
        if(px<0||py<0||px>=board.Width||py>=board.Height)return false; // Ignore the letterbox.
        boardX=(int)(px*BoardWidth/board.Width);
        boardY=(int)(py*BoardHeight/board.Height);
        return true;
    }
}
