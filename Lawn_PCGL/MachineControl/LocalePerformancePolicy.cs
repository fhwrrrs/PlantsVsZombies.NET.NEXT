using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Xml;
using System.Security.Cryptography;
using System.Text;

namespace PvzNext.OriginalLocaleCompatibility;

// Pure, read-only compatibility admission; not a switch to OS/CRT locale.
// The managed resource consumer already uses Unicode string paths and StreamReader.
// Only the exact reviewed resource root and ASCII path profile are admitted.
// A caller must independently pin the reviewed game build and language policy.
public sealed record LocaleAdmission(bool Allowed,string Status,int Files,int ManifestPathValues,string PathDigest);
public static class LocalePerformancePolicy
{
    static bool Ascii(string s) => s.Length > 0 && s.All(c => c >= 0x20 && c <= 0x7e);
    // Call only from a host that has independently bound the actual game
    // resource root and reviewed managed game build. This compares path
    // inventory, not file bytes or an OS locale capability.
    public static LocaleAdmission InspectPinned(string resourceRoot,string expectedPathDigest,int expectedFiles,int expectedManifestPathValues)
    {
        var x=Inspect(resourceRoot);
        if(!x.Allowed)return x;
        return x.PathDigest==expectedPathDigest&&x.Files==expectedFiles&&x.ManifestPathValues==expectedManifestPathValues
            ? x : x with {Allowed=false,Status="reviewed-resource-profile-drift"};
    }
    public static LocaleAdmission Inspect(string resourceRoot)
    {
        int count=0,attrs=0;
        var paths=new List<string>();
        LocaleAdmission Refuse(string why)=>new(false,why,count,attrs,"");
        try
        {
            string root=Path.GetFullPath(resourceRoot);
            if(!Directory.Exists(root)||!Ascii(root))return Refuse("unavailable-or-non-ascii-root");
            if((File.GetAttributes(root)&FileAttributes.ReparsePoint)!=0)return Refuse("unreviewed-root-reparse");
            var pending=new Stack<string>();pending.Push(root);
            while(pending.Count>0)
            {
                foreach(string child in Directory.EnumerateFileSystemEntries(pending.Pop()))
                {
                    string rel=Path.GetRelativePath(root,child).Replace(Path.DirectorySeparatorChar,'/');
                    if(!Ascii(rel)||rel.StartsWith("../",StringComparison.Ordinal)||Path.IsPathRooted(rel))return Refuse("non-ascii-or-outside-resource-path");
                    var attr=File.GetAttributes(child);
                    if((attr&FileAttributes.ReparsePoint)!=0)return Refuse("unreviewed-child-reparse");
                    if((attr&FileAttributes.Directory)!=0){pending.Push(child);continue;}
                    paths.Add(rel);if(++count>100000)return Refuse("resource-count-limit");
                }
            }
            foreach(var manifest in new[]{"resources.xml","todresources.xml"})
            {
                string file=Path.Combine(root,manifest);
                if(!File.Exists(file))return Refuse("missing-required-manifest");
                var settings=new XmlReaderSettings{DtdProcessing=DtdProcessing.Prohibit,XmlResolver=null,MaxCharactersInDocument=16_000_000};
                using var reader=XmlReader.Create(file,settings);
                while(reader.Read())
                {
                    if(reader.NodeType!=XmlNodeType.Element||!reader.HasAttributes)continue;
                    while(reader.MoveToNextAttribute())
                    {
                        if(!string.Equals(reader.LocalName,"path",StringComparison.OrdinalIgnoreCase))continue;
                        ++attrs;
                        string val=reader.Value;
                        if(!Ascii(val))return Refuse("non-ascii-manifest-resource-path");
                        // Ordinary manifest asset keys may contain backslashes or engine ! refs.
                        // Do not resolve or open any declared external path.
                        if(val.Contains("..",StringComparison.Ordinal)||Path.IsPathRooted(val))return Refuse("unreviewed-manifest-resource-path");
                        paths.Add(manifest+":"+attrs+":"+val);
                    }
                    reader.MoveToElement();
                }
            }
            paths.Sort(StringComparer.Ordinal);
            string digest=Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(string.Join("\n",paths)))).ToLowerInvariant();
            return new(true,"managed-unicode-no-legacy-locale-switch-required",count,attrs,digest);
        }
        catch(Exception ex) when(ex is IOException or UnauthorizedAccessException or XmlException or ArgumentException or NotSupportedException)
        {return Refuse("resource-inspection-failed");}
    }
}
