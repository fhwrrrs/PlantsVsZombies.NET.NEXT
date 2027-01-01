using System;
using System.IO;
using PvzNext.OriginalLocaleCompatibility;

namespace Lawn.MachineControl;
internal static class NativeLocalePerformanceAdmission
{
    // Fixed audited FE resource name/manifest profile; checks managed paths,
    // does not change OS, thread culture, Unicode resource strings, or RNG.
    internal const string ReviewedDigest="1eb30439d6aaaff3dbdfb96b39cf6e1c5ec9607476f3283cad87aebfb53780f7";
    internal static LocaleAdmission InspectActualGameContent()
    {
        try
        {
            // The same CWD Content root used by LawnApp. No protocol-supplied path.
            var resource=new DirectoryInfo(Path.Combine(Environment.CurrentDirectory,"Content"));
            if(!resource.Exists)return new(false,"actual-game-content-missing",0,0,"");
            if((resource.Attributes&FileAttributes.ReparsePoint)!=0)
            {
                if(resource.ResolveLinkTarget(true) is not DirectoryInfo real)
                    return new(false,"actual-content-root-unresolved",0,0,"");
                resource=real;
            }
            return LocalePerformancePolicy.InspectPinned(resource.FullName,ReviewedDigest,567,533);
        }
        catch(Exception ex) when(ex is IOException or UnauthorizedAccessException or ArgumentException or NotSupportedException)
        {return new(false,"actual-game-content-unavailable",0,0,"");}
    }
}
