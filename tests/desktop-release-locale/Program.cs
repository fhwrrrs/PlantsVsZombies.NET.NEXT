using System;
using System.IO;
var dir = Directory.CreateTempSubdirectory("pvz-locale-").FullName;
try {
    var img = Path.Combine(dir,"images","480x800");
    void Mark(string locale, bool image, bool strings) {
        Directory.CreateDirectory(Path.Combine(img,locale));
        if (image) File.WriteAllBytes(Path.Combine(img,locale,"pvz_logo.png"), Array.Empty<byte>());
        if (strings) File.WriteAllText(Path.Combine(dir,"LawnStrings_"+locale+".txt"),"test");
    }
    void Check(string wanted,string actual) {
        if (Sexy.ReleaseStartupMessage.InstalledLocale(dir,wanted)!=actual) throw new Exception(wanted+" expected "+actual);
    }
    Check("zh_cn","zh_cn"); // report the normal error if there are no valid alternatives
    Mark("en",true,true);Check("zh_cn","en");
    Mark("zh_cn",true,false);Check("zh_cn","en"); // translations missing
    Mark("de",false,true);Check("de","en"); // title art missing
    Mark("zh_cn",false,true);Check("zh_cn","zh_cn"); // complete Chinese pack is preserved
    Mark("de",true,false);Check("de","de");Check("en","en");
    Console.WriteLine("PASS: seven installed-language cases");
} finally {Directory.Delete(dir,true);}
