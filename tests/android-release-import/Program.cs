using System.IO.Compression;
using Pvz.Next.AndroidVk.Host;
using Pvz.Astra.AndroidVk;
using System.Globalization;
var root=Path.Combine(Path.GetTempPath(),"pvz-import-test-"+Guid.NewGuid().ToString("N"));
Directory.CreateDirectory(root);
string[] names=["Content/resources.xml","Content/images/480x800/titlescreen.png","Content/images/480x800/en/pvz_logo.png","Content/sample.xnb"];
int count=0;
void Check(bool ok,string label){if(!ok)throw new Exception(label);Console.WriteLine($"PASS {++count}: {label}");}
MemoryStream Zip(IEnumerable<string> entries,CompressionLevel level){
    var m=new MemoryStream();
    using(var z=new ZipArchive(m,ZipArchiveMode.Create,true)){
        foreach(var n in entries){ using var s=z.CreateEntry(n,level).Open();s.WriteByte(88); }
    }
    m.Position=0;return m;
}
try{
    Check(ContentImport.Placed(null)==null&&ContentImport.Placed(root)==null,"Fresh install needs user resources");
    foreach(var n in names){
        var path=Path.Combine(root,n);Directory.CreateDirectory(Path.GetDirectoryName(path)!);File.WriteAllBytes(path,[1]);
    }
    Check(ContentImport.Placed(root)==root,"Compatible directly placed Content recognized");
    File.WriteAllBytes(Path.Combine(root,names[0]),[]);Check(ContentImport.Placed(root)==null,"Incomplete/empty manual manifest not launched");
    string store=Path.Combine(root,"private");Check(ContentImport.Active(store)==null,"No unused import selected");
    var save=Path.Combine(root,"lawn-save","user1.dat");Directory.CreateDirectory(Path.GetDirectoryName(save)!);File.WriteAllText(save,"sentinel");
    foreach(var level in new[]{CompressionLevel.NoCompression,CompressionLevel.Optimal}){
        using var source=Zip(names,level);var receipt=await ContentImport.ImportAsync(source,store);
        Check(receipt.Files==4&&ContentImport.Active(store)==receipt.ImportedFolder,$"{level} import committed and directly selectable");
    }
    var before=ContentImport.Active(store);
    foreach(var invalid in new[]{names.Skip(1).ToArray(),names.Select(n=>"wrapper/"+n).ToArray(),names.Append("Content/../bad.txt").ToArray(),names.Append("Content/tool.exe").ToArray()}){
        bool failed=false; using var source=Zip(invalid,CompressionLevel.Optimal);
        try{await ContentImport.ImportAsync(source,store);}catch(InvalidDataException){failed=true;}
        Check(failed&&before==ContentImport.Active(store),"Invalid import rejected; previous resource selection retained");
    }
    Check(File.ReadAllText(save)=="sentinel","Import never modifies save directory");
    CultureInfo.CurrentCulture = CultureInfo.GetCultureInfo("zh-CN");
    CultureInfo.CurrentUICulture = CultureInfo.GetCultureInfo("zh-CN");
    Check(AndroidLanguagePolicy.Select(before!,null)=="en","Fresh Chinese-system install selects English when no locale configured");
    Check(AndroidLanguagePolicy.Select(before!,"zh_cn")=="en","Missing configured Chinese assets fall back to English");
    var zhLogo=Path.Combine(before!,"Content/images/480x800/zh_cn/pvz_logo.png");
    var zhStrings=Path.Combine(before!,"Content/LawnStrings_zh_cn.txt");
    Directory.CreateDirectory(Path.GetDirectoryName(zhLogo)!);
    File.WriteAllBytes(zhLogo,[1]);
    Check(AndroidLanguagePolicy.Select(before!,"zh_cn")=="en","Partial Chinese assets still fall back");
    File.WriteAllBytes(zhStrings,[1]);
    Check(AndroidLanguagePolicy.Select(before!,"zh_cn")=="zh_cn","Available explicit language retained");
    Check(AndroidLanguagePolicy.Select(before!,"../../escape")=="en","Unrecognized locale cannot form a resource path");
}finally{Directory.Delete(root,true);}
