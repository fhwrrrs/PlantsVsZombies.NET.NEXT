using System;
using System.IO;

namespace Pvz.Astra.AndroidVk;

// The importer already accepts English GL resources without requiring an OS locale.
// A formerly selected language must not prevent such resources reaching the game.
internal static class AndroidLanguagePolicy
{
    internal static string Select(string resourceRoot, string? requested)
    {
        if(requested is null or "en")return "en";
        if(requested is not ("fr" or "de" or "es" or "it" or "zh_cn"))return "en";
        return NonEmpty(Path.Combine(resourceRoot,"Content","images","480x800",requested,"pvz_logo.png"))
            && NonEmpty(Path.Combine(resourceRoot,"Content","LawnStrings_"+requested+".txt"))
            ? requested : "en";
    }

    private static bool NonEmpty(string path)
    {
        try{return new FileInfo(path) is {Exists:true,Length:>0};}
        catch(IOException){return false;}
        catch(UnauthorizedAccessException){return false;}
    }
}
