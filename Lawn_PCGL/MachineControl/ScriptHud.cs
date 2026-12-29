#if PVZ_MACHINE_CONTROL
using System;
using System.Collections.Generic;
using System.Buffers.Binary;
using System.Globalization;
using System.IO;
using System.Text;
using Microsoft.Xna.Framework;
using Sexy;

namespace Lawn.MachineControl;

// Ordinary script-only overlay. No game-state writes, no arbitrary files,
// no access to hidden information. A finite list exists only while enabled.
internal sealed class ScriptHud : IDisposable
{
    private sealed record Shape(int Kind,int X,int Y,int W,int H,int Anchor,uint Color,uint Background,bool HasBackground,string Text);
    private readonly Dictionary<Shape,int> items=new();
    private long epoch=-1;
    private int tick;
    private bool active;
    private int rectDraws,textDraws,drawRejected;
    private StashFont fallback;private bool fallbackTried;
    private const int Limit=128;
    internal void Observe(long nextEpoch,int nextTick,bool nextActive)
    {
        if(!nextActive||nextEpoch!=epoch)items.Clear();
        epoch=nextEpoch;tick=nextTick;active=nextActive;
        foreach(var pair in new List<KeyValuePair<Shape,int>>(items))
            if(pair.Value<=tick)items.Remove(pair.Key);
    }
    private static bool I(string s,int min,int max,out int v)=>int.TryParse(s,NumberStyles.AllowLeadingSign,CultureInfo.InvariantCulture,out v)&&v>=min&&v<=max;
    private static bool U(string s,out uint v)=>uint.TryParse(s,NumberStyles.None,CultureInfo.InvariantCulture,out v);
    internal object Status()=>new {ok=true,enabled=true,count=items.Count,rectDraws,textDraws,drawRejected,tick};
    internal object Request(string[] a)
    {
        if(a.Length==2&&a[1]=="status")return Status();
        if(!active)return Protocol.Error("hud-inactive");
        if(a.Length<4||!long.TryParse(a[2],NumberStyles.None,CultureInfo.InvariantCulture,out long e)||e!=epoch||
            !I(a[3],0,int.MaxValue,out int observed)||observed>tick||tick-observed>32)
            return Protocol.Error("hud-stale-observation");
        Shape shape=null;int duration=0;
        if(a[1]=="rect"&&a.Length==11&&I(a[4],-4096,4096,out int x)&&I(a[5],-4096,4096,out int y)&&
           I(a[6],1,1024,out int w)&&I(a[7],1,1024,out int h)&&I(a[8],0,3,out int pos)&&
           U(a[9],out uint color)&&I(a[10],1,3000,out duration))
            shape=new(0,x,y,w,h,pos,color,0,false,"");
        else if(a[1]=="text"&&a.Length==12&&I(a[4],-4096,4096,out x)&&I(a[5],-4096,4096,out y)&&
            I(a[6],0,3,out pos)&&U(a[7],out color)&&U(a[8],out uint background)&&
            I(a[9],0,1,out int bkg)&&I(a[10],1,3000,out duration)&&a[11].Length is >=2 and <=160&&a[11].Length%2==0)
        {
            try
            {
                string text=new UTF8Encoding(false,true).GetString(Convert.FromHexString(a[11]));
                if(text.Length==0||Array.Exists(text.ToCharArray(),char.IsControl))return Protocol.Error("hud-invalid-text");
                shape=new(1,x,y,0,0,pos,color,background,bkg==1,text);
            }
            catch(ArgumentException){return Protocol.Error("hud-invalid-text");}
            catch(FormatException){return Protocol.Error("hud-invalid-text");}
        }
        if(shape==null)return Protocol.Error("hud-invalid-shape");
        if(!items.ContainsKey(shape)&&items.Count>=Limit)return Protocol.Error("hud-capacity");
        items[shape]=(int)Math.Min(int.MaxValue,(long)tick+duration+1);
        return new {ok=true,result="hud-accepted",tick,count=items.Count};
    }
    // FontStash's current rasterizer takes a standalone SFNT, not a TTC.
    // Derive one named system collection face in memory, with bounded checks;
    // no font bytes are written to the filesystem or distributed.
    private static byte[] SystemFontFace(string path,int face)
    {
        const int maxBytes=64*1024*1024;
        if(new FileInfo(path).Length is <=0 or >maxBytes)throw new InvalidDataException("system font size");
        byte[] source=File.ReadAllBytes(path);
        uint Read(int offset)
        {
            if(offset<0||offset>source.Length-4)throw new InvalidDataException("font offset");
            return BinaryPrimitives.ReadUInt32BigEndian(source.AsSpan(offset,4));
        }
        if(Read(0)!=0x74746366u)return source; // non-collection SFNT
        uint faces=Read(8);
        if(faces==0||faces>64||face<0||face>=faces)throw new InvalidDataException("font face");
        int offset=checked((int)Read(12+4*face));
        if(offset<0||offset>source.Length-12)throw new InvalidDataException("font directory");
        int count=BinaryPrimitives.ReadUInt16BigEndian(source.AsSpan(offset+4,2));
        if(count<1||count>256||offset>source.Length-(12+16*count))throw new InvalidDataException("font tables");
        int header=12+16*count,outputLength=header;
        var tables=new (int start,int size,int dest)[count];
        for(int i=0;i<count;++i)
        {
            int record=offset+12+16*i;
            int start=checked((int)Read(record+8)),size=checked((int)Read(record+12));
            if(start<0||size<0||start>source.Length-size)throw new InvalidDataException("font table bounds");
            tables[i]=(start,size,outputLength);
            outputLength=checked(outputLength+((size+3)&~3));
            if(outputLength>maxBytes)throw new InvalidDataException("font collection face size");
        }
        byte[] output=new byte[outputLength];
        source.AsSpan(offset,header).CopyTo(output);
        for(int i=0;i<count;++i)
        {
            var t=tables[i];source.AsSpan(t.start,t.size).CopyTo(output.AsSpan(t.dest,t.size));
            BinaryPrimitives.WriteUInt32BigEndian(output.AsSpan(12+16*i+8,4),(uint)t.dest);
        }
        return output;
    }
    private Font TextFont(string text)
    {
        var basic=Resources.FONT_CONTINUUMBOLD14;
        if(basic!=null)
        {
            bool supported=true;
            foreach(char c in text)if(!char.IsWhiteSpace(c)&&basic.CharWidth(c)<=0){supported=false;break;}
            if(supported)return basic;
        }
        if(!fallbackTried)
        {
            fallbackTried=true;
            // Only fixed normal OS font locations. No script-supplied path,
            // no network and no bundled third-party font data.
            var paths=OperatingSystem.IsWindows()?new[]{
                (Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Fonts),"msyh.ttc"),0),
                (Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Fonts),"simhei.ttf"),0)}:
                new[]{("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",2),("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",0)};
            foreach(var (path,face) in paths)if(Path.IsPathFullyQualified(path)&&File.Exists(path))
            {
                StashFont attempt=null;
                try
                {
                    attempt=new StashFont();
                    using(var stream=new MemoryStream(SystemFontFace(path,face),false))attempt.mSystem.AddFont(stream);
                    var layer=attempt.mSystem.GetFont(22);
                    attempt.AddLayer(layer);
                    attempt.mHeight=-(int)layer.MeasureString("ABCD").Y;
                    attempt.mAscent=-22;
                    if(attempt.CharWidth('中')<=0)throw new InvalidOperationException("font lacks CJK");
                    fallback=attempt;break;
                }
                catch(Exception ex) when(ex is not OutOfMemoryException and not StackOverflowException and not AccessViolationException)
                {if((object)attempt?.mSystem is IDisposable disposable)disposable.Dispose();}
            }
        }
        if(fallback!=null)
        {
            foreach(char c in text)if(!char.IsWhiteSpace(c)&&fallback.CharWidth(c)<=0)return null;
        }
        return fallback;
    }
    public void Dispose()
    {
        items.Clear();
        if((object)fallback?.mSystem is IDisposable owner)owner.Dispose();
        fallback=null;
    }
    private static Color ToColor(uint argb)=>new((int)((argb>>16)&255),(int)((argb>>8)&255),(int)(argb&255),(int)(argb>>24));
    internal void Draw(Graphics g)
    {
        if(!active||items.Count==0)return;
        var rejected=new List<Shape>();
        g.PushState();
        try
        {
            g.SetDrawMode(Graphics.DrawMode.DRAWMODE_NORMAL);
            foreach(var shape in items.Keys)
            {
                try
                {
                int w=shape.W,h=shape.H;
                if(shape.Kind==1)
                {
                    var font=TextFont(shape.Text);
                    if(font==null){rejected.Add(shape);continue;}
                    g.SetFont(font);w=font.StringWidth(shape.Text);h=font.GetHeight();
                    if(w<=0||h<=0){rejected.Add(shape);continue;}
                }
                // Anchor selects the quadrant relative to the submitted point.
                int x=shape.Anchor>=2?shape.X-w:shape.X;
                int y=shape.Anchor is 0 or 2?shape.Y-h:shape.Y;
                if(shape.Kind==0)
                {
                    g.SetColor(ToColor(shape.Color));g.FillRect(x,y,w,h);
                    if(rectDraws<int.MaxValue)rectDraws++;
                }
                else
                {
                    if(shape.HasBackground){g.SetColor(ToColor(shape.Background));g.FillRect(x,y,w,h);}
                    g.SetColor(ToColor(shape.Color));g.DrawString(shape.Text,x,y+g.GetFont().GetAscent());
                    if(textDraws<int.MaxValue)textDraws++;
                }
                }
                catch(Exception ex) when(shape.Kind==1&&ex is not OutOfMemoryException and not StackOverflowException and not AccessViolationException)
                {
                    // A valid Unicode string may not be supported by the
                    // currently loaded sprite font. Do not crash gameplay
                    // or count a failed native draw as successful.
                    rejected.Add(shape);
                }
            }
        }
        finally{g.PopState();}
        foreach(var shape in rejected){items.Remove(shape);if(drawRejected<int.MaxValue)drawRejected++;}
    }
}
#endif
