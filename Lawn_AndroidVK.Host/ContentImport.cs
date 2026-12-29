using System.IO.Compression;
using System.Security.Cryptography;
using System.Text;

namespace Pvz.Next.AndroidVk.Host;

public static class ContentImport
{
    // Published content is versioned and separate from saves. Publishing a new
    // version cannot replace a save or break the previous ready content directory.
    private const int EntriesLimit=5000;
    private const long ArchiveLimit=128L*1024*1024,ExpandedLimit=320L*1024*1024,FileLimit=45L*1024*1024;
    private static readonly HashSet<string> DataExtensions=new(StringComparer.OrdinalIgnoreCase){
        ".xnb",".png",".jpg",".jpeg",".gif",".bmp",".tga",".dds",".webp",".xml",
        ".mp3",".ogg",".wav",".ttf",".otf",".fnt",".json",".txt",
    };
    private static readonly string[] Required={
        "Content/resources.xml",
        "Content/images/480x800/titlescreen.png",
        "Content/images/480x800/en/pvz_logo.png",
    };

    public sealed record Receipt(string ImportedFolder, int Files, long UnpackedBytes, string ArchiveSha256);

    public static async Task<Receipt> ImportAsync(Stream selectedZip, string privateContentStore, CancellationToken stop=default)
    {
        ArgumentNullException.ThrowIfNull(selectedZip);
        Directory.CreateDirectory(privateContentStore);
        var transaction=Path.Combine(privateContentStore,".incoming-"+Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(transaction);
        var payload=Path.Combine(transaction,"content");
        Directory.CreateDirectory(payload);
        var packed=Path.Combine(transaction,"input.zip");
        try {
            string sha;
            using (var outFile=new FileStream(packed,FileMode.CreateNew,FileAccess.ReadWrite,FileShare.None,81920,true))
            {
                await CopyBounded(selectedZip,outFile,ArchiveLimit,stop,null);
                outFile.Position=0;
                sha=Convert.ToHexString(await SHA256.HashDataAsync(outFile,stop)).ToLowerInvariant();
            }
            using var zip=ZipFile.OpenRead(packed);
            if(zip.Entries.Count is 0 or >EntriesLimit)
                throw new InvalidDataException("ZIP 内容数量不正确。");
            int files=0;
            long unpacked=0;
            var names=new Dictionary<string,(string spelling,bool file)>(StringComparer.OrdinalIgnoreCase);
            var seen=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach(var entry in zip.Entries){
                stop.ThrowIfCancellationRequested();
                string full=entry.FullName;
                bool isDir=full.EndsWith('/');
                // Optional top-level plain-text packaging notes are inert and not extracted.
                if(!full.Contains('/')&&!UnsafePart(full)&&full.EndsWith(".txt",StringComparison.OrdinalIgnoreCase)
                   &&entry.Length<=256L*1024&&((entry.ExternalAttributes>>16)&0xF000) is 0 or 0x8000)continue;
                if(isDir&&entry.Length!=0)throw new InvalidDataException("目录项不能携带数据。");
                if(isDir)full=full[..^1];
                string[] parts=full.Split('/');
                if(full.Length>240||parts.Length>12||parts.Any(UnsafePart)||
                   parts[0]!="Content" || parts.Length==1&&!isDir)
                    throw new InvalidDataException("请选择目录以 Content/ 开头的 GL 资源 ZIP。");
                var type=(entry.ExternalAttributes>>16)&0xF000;
                if(type!=0&&(isDir?type!=0x4000:type!=0x8000))
                    throw new InvalidDataException("资源 ZIP 需只含普通文件/目录。");
                if(!seen.Add(full))throw new InvalidDataException("ZIP 内有重复文件或目录。");
                string path=payload,relative="";
                for(int i=0;i<parts.Length;++i){
                    string part=parts[i];
                    relative=i==0?part:relative+"/"+part;
                    bool file=!isDir&&i==parts.Length-1;
                    if(names.TryGetValue(relative,out var prior)&&(prior.spelling!=relative||prior.file!=file))
                        throw new InvalidDataException("资源名大小写或文件／目录冲突。");
                    names[relative]=(relative,file);
                    path=Path.Combine(path,part);
                    if(!file)Directory.CreateDirectory(path);
                }
                if(isDir)continue;
                if(!DataExtensions.Contains(Path.GetExtension(path)))
                    throw new InvalidDataException("资源 ZIP 不能包含程序或脚本。");
                if(entry.Length>FileLimit||entry.Length>ExpandedLimit-unpacked)
                    throw new InvalidDataException("资源 ZIP 展开后超出大小限制。");
                await using var input=entry.Open();
                await using var output=new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.None,81920,true);
                long actual=await CopyBounded(input,output,entry.Length,stop,entry.Crc32);
                if(actual!=entry.Length)throw new InvalidDataException("资源 ZIP 文件长度不符。");
                unpacked+=actual;++files;
            }
            foreach(string item in Required)
                if(!names.TryGetValue(item,out var exact)||!exact.file||exact.spelling!=item||
                   new FileInfo(Path.Combine(payload,item)).Length==0)
                    throw new InvalidDataException("缺少 GL 资源："+item);
            if(!names.Keys.Any(n=>n.StartsWith("Content/",StringComparison.Ordinal)&&n.EndsWith(".xnb",StringComparison.OrdinalIgnoreCase)))
                throw new InvalidDataException("ZIP 没有游戏所需的 XNB 内容文件。");
            stop.ThrowIfCancellationRequested();
            string installed=Path.Combine(privateContentStore,"content-v2-"+sha);
            if(!Directory.Exists(installed))Directory.Move(payload,installed);
            // Atomically replace a tiny pointer only after every file passed. Old
            // installs remain readable if import fails or storage is interrupted.
            string pointer=Path.Combine(transaction,"active.txt");
            using (var f=new FileStream(pointer,FileMode.CreateNew,FileAccess.Write,FileShare.None))
            {
                byte[] bytes=Encoding.ASCII.GetBytes(Path.GetFileName(installed)+"\n");
                f.Write(bytes); f.Flush(true);
            }
            File.Move(pointer,Path.Combine(privateContentStore,"active.txt"),true);
            return new Receipt(installed,files,unpacked,sha);
        }
        finally{
            if(Directory.Exists(transaction))Directory.Delete(transaction,true);
        }
    }

    // Accept an already placed GL Content/ without copying it, changing its files
    // or depending on Android's restricted shared directory access.
    public static string? Placed(string? packageFiles)
    {
        if(string.IsNullOrEmpty(packageFiles))return null;
        try
        {
            return Required.All(rel=>new FileInfo(Path.Combine(packageFiles,rel)) is {Exists:true,Length:>0})
                ? packageFiles : null;
        }
        catch(Exception e) when(e is IOException or UnauthorizedAccessException){return null;}
    }

    public static string? Active(string privateContentStore)
    {
        var pointer=Path.Combine(privateContentStore,"active.txt");
        if(!File.Exists(pointer)||new FileInfo(pointer).Length>80)return null;
        string name=File.ReadAllText(pointer,Encoding.ASCII).Trim();
        if(name.Length!=75||!name.StartsWith("content-v2-",StringComparison.Ordinal)||
           name.AsSpan(11).IndexOfAnyExcept("0123456789abcdef")>=0) return null;
        string path=Path.Combine(privateContentStore,name);
        return Required.All(rel=>File.Exists(Path.Combine(path,rel)))?path:null;
    }

    private static bool UnsafePart(string part) =>
        part.Length==0||part.Length>120||part is "." or ".."||
        part.StartsWith(' ')||part.EndsWith(' ')||part.EndsWith('.')||
        part.Any(c=>char.IsControl(c)||c is '\\' or ':' or '\0');

    private static readonly uint[] ZipCrcTable=Enumerable.Range(0,256).Select(i=>{
        uint state=(uint)i;
        for(int bit=0;bit<8;bit++)state=(state>>1)^((state&1)==0?0u:0xedb88320u);
        return state;
    }).ToArray();

    private static async Task<long> CopyBounded(Stream input, Stream output, long limit,CancellationToken stop,uint? expectedZipCrc){
        long total=0;var buffer=new byte[81920];uint crc=uint.MaxValue;
        for(;;){
            int n=await input.ReadAsync(buffer,stop);
            if(n==0){
                if(expectedZipCrc.HasValue&&expectedZipCrc.Value!=~crc)
                    throw new InvalidDataException("ZIP 文件校验不一致。");
                return total;
            }
            if(expectedZipCrc.HasValue)
                for(int i=0;i<n;i++)crc=(crc>>8)^ZipCrcTable[(int)((crc^buffer[i])&255)];
            if(n>limit-total)throw new InvalidDataException("ZIP 数据量超出限制。");
            await output.WriteAsync(buffer.AsMemory(0,n),stop);
            total+=n;
        }
    }
}
