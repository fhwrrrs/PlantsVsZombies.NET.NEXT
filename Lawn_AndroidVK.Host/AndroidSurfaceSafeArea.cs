using System.Runtime.InteropServices;

namespace Pvz.Next.AndroidVk.Host;

internal static class AndroidSurfaceSafeArea
{
    [DllImport("pvzvkmanagedhost",CallingConvention=CallingConvention.Cdecl,EntryPoint="Pvz_AndroidSurfaceBounds")]
    private static extern void Query(out int w,out int h,out int left,out int top,out int right,out int bottom);

    internal static BoardGeometry.SafeArea Read(){
        Query(out int w,out int h,out int left,out int top,out int right,out int bottom);
        return new BoardGeometry.SafeArea(w,h,left,top,right,bottom);
    }
}
