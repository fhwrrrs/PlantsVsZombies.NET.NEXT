#if DESKTOP_VULKAN
using System;
using System.Collections.Generic;
using Lawn;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Sexy.TodLib;

namespace Sexy;

// Pre-jitter, true submitted triangle witness. No render modification or SDK activation.
// Unknown correspondence is explicitly reactive, never treated as measured zero motion.
internal static class TemporalGeometry
{
    internal enum PaintClass { Scene, Hud, Reactive, Unclassified, OccludedUi }
    internal readonly record struct ScopeKey(object Owner,int OwnerGeneration,RenderObjectType Kind,int StaticPart,bool Prepass);
    internal readonly record struct TrackKey(Reanimation Animation,long Generation,int Index,int Group,int Visit);
    internal readonly record struct Key(ScopeKey Scope,TrackKey Track,int Ordinal,int Part);
    internal readonly record struct Triangle(Key Key,Texture2D Image,SamplerState Sampler,BlendState Blend,Rectangle Clip,
        VertexPositionColorTexture A,VertexPositionColorTexture B,VertexPositionColorTexture C,int ZOrder,int PaintOrder,PaintClass Paint);
    internal readonly record struct Sample(Triangle Current,Triangle Previous,Vector2 A,Vector2 B,Vector2 C,bool Known,string Reason,
        bool GeometryKnown=false,Vector2 GeometryA=default,Vector2 GeometryB=default,Vector2 GeometryC=default);
    private static readonly List<Triangle> first=new(8192),second=new(8192);
    private static List<Triangle> current=first,previous=second;
    private static readonly List<Sample> samples=new(8192);
    private static readonly List<Sample> wideStripSamples=new(2);
    private static readonly List<Rectangle> laterWorldBounds=new(512);
    private static int wideBackdropFirst=-1;
    private static bool wideEdgeComposite;
    private static readonly Dictionary<Key,Triangle> lookup=new(8192);
    private static readonly HashSet<Key> duplicateKeys=new();
    private static readonly Dictionary<(ScopeKey,Reanimation,long,int,int),int> visits=new();
    private static Board lastBoard,board;
    private static RenderTarget2D sourceTarget;
    private static int previousTick,ordinal,paintOrder,z,unsupported;
    private static string firstUnknown;
    private static ScopeKey scope;
    private static TrackKey track;
    private static PaintClass paint;
    private static bool inScope, active, canMatch;
    internal static IReadOnlyList<Sample> Samples=>samples;
    internal static IReadOnlyList<Sample> WideStripSamples=>wideStripSamples;
    internal static bool WideEdgeComposite=>wideEdgeComposite;
    internal static bool Active=>active;
    internal static Rectangle SourceBounds=>sourceTarget?.Bounds??new Rectangle(0,0,800,480);
    internal static int UnclassifiedPrimitivePaths=>unsupported;
    internal static string UnclassifiedReason=>firstUnknown;

    internal static void Begin(Board b,RenderTarget2D target=null)
    {
        active=b!=null;
        board=b;sourceTarget=target; current.Clear(); samples.Clear();wideStripSamples.Clear();wideBackdropFirst=-1;wideEdgeComposite=false;visits.Clear();
        // Motion is displacement between actual rendered images, not update ticks.
        // MonoGame can catch up 50 fixed 10 ms updates after a slow GPU present.
        // Keep the same board and a bounded monotonic catch-up window, while
        // per-object generation, UV/state and 128-pixel displacement checks
        // still reject births, teleports, ambiguous or unrelated primitives.
        canMatch=b!=null&&IsContinuousRenderPair(ReferenceEquals(lastBoard,b),previousTick,b.mMainCounter);
        unsupported=0;firstUnknown=null;paintOrder=0;ordinal=0;scope=default;track=default;paint=PaintClass.Unclassified;inScope=false;
    }
    internal static bool IsContinuousRenderPair(bool sameBoard,int previous,int current)
        =>sameBoard&&(long)current-previous is >=0 and <=64;

    private static PaintClass Classify(RenderObjectType kind)
    {
        return kind switch {
            RenderObjectType.TopUi or RenderObjectType.BottomUi or RenderObjectType.CoinBank or RenderObjectType.ScreenFade or RenderObjectType.CursorPreview => PaintClass.Hud,
            RenderObjectType.Particle or RenderObjectType.Fog or RenderObjectType.Storm => PaintClass.Reactive,
            _ => PaintClass.Scene
        };
    }
    private static object Owner(RenderItem item)
    {
        return (object)item.mPlant??(object)item.mZombie??(object)item.mCoin??item.mProjectile??
            (object)item.mCursorPreview??item.mParticleSytem??item.mReanimation??item.mGridItem??(object)item.mMower??board;
    }
    internal static Scope Enter(RenderItem item,bool prepass)=>new(item,prepass);
    internal static Scope EnterWidget(Widget widget)=>new(widget);
    internal static Scope EnterParticle(TodParticle particle)=>new(particle);
    // Fog/rain tiles have stable explicit identities in their respective draw loops,
    // not a changing ordinal in a list. Rain wrap changes the generation key.
    internal static Scope EnterWeatherTile(Board owner, RenderObjectType kind, int tile, long generation=0)
        => new(owner,kind,tile,generation,PaintClass.Reactive);
    internal static Scope EnterWeatherOverlay(Board owner)
        => new(owner,RenderObjectType.Storm,-1,0,PaintClass.Hud);
    internal readonly struct Scope:IDisposable
    {
        private readonly ScopeKey oldScope;
        private readonly TrackKey oldTrack;
        private readonly PaintClass oldPaint;
        private readonly bool wasInScope,entered;
        private readonly int oldOrdinal,oldZ;
        internal Scope(RenderItem item,bool prepass)
        {
            oldScope=scope;oldTrack=track;oldPaint=paint;wasInScope=inScope;
            oldOrdinal=ordinal;oldZ=z;entered=active&&item!=null;
            if(!entered)return;
            object owner=Owner(item);
            int generation=(owner as GameObject)?.TemporalGenerationId??0;
            scope=new ScopeKey(owner,generation,item.mRenderObjectType,item.mBoardGridY,prepass);
            z=item.mZPos;ordinal=0;track=default;paint=Classify(item.mRenderObjectType);inScope=true;
        }
        internal Scope(Widget widget)
        {
            oldScope=scope;oldTrack=track;oldPaint=paint;wasInScope=inScope;
            oldOrdinal=ordinal;oldZ=z;entered=active&&widget!=null;
            if(!entered)return;
            scope=new ScopeKey(widget,0,RenderObjectType.TopUi,0,false);z=int.MaxValue;
            ordinal=0;track=default;paint=PaintClass.Hud;inScope=true;
        }
        internal Scope(TodParticle particle)
        {
            oldScope=scope;oldTrack=track;oldPaint=paint;wasInScope=inScope;
            oldOrdinal=ordinal;oldZ=z;entered=active&&inScope&&particle!=null;
            if(!entered)return;
            // Valid individual identity rather than emitter list ordinal; generation changes on every pool acquisition.
            scope=new ScopeKey(particle,particle.TemporalGeneration,RenderObjectType.Particle,0,false);
            ordinal=0;track=default;paint=PaintClass.Reactive;inScope=true;
        }
        internal Scope(Board owner,RenderObjectType kind,int tile,long generation,PaintClass layer)
        {
            oldScope=scope;oldTrack=track;oldPaint=paint;wasInScope=inScope;
            oldOrdinal=ordinal;oldZ=z;entered=active&&inScope&&owner!=null;
            if(!entered)return;
            scope=new ScopeKey(owner,0,kind,tile,false);
            track=new TrackKey(null,generation,0,0,0);ordinal=0;paint=layer;inScope=true;
        }
        public void Dispose(){if(!entered)return;scope=oldScope;track=oldTrack;paint=oldPaint;inScope=wasInScope;ordinal=oldOrdinal;z=oldZ;}
    }
    internal static AnimationScope Track(Reanimation animation,int index,int group)=>new(animation,index,group);
    internal readonly struct AnimationScope:IDisposable
    {
        private readonly TrackKey old;private readonly int oldOrdinal;private readonly bool entered;
        internal AnimationScope(Reanimation animation,int index,int group)
        {
            old=track;oldOrdinal=ordinal;entered=active&&inScope&&animation!=null;
            if(!entered)return;
            var k=(scope,animation,animation.TemporalGeneration,index,group);
            visits.TryGetValue(k,out int visit);visits[k]=visit+1;
            track=new TrackKey(animation,animation.TemporalGeneration,index,group,visit);ordinal=0;
        }
        public void Dispose(){if(!entered)return;track=old;ordinal=oldOrdinal;}
    }
    internal static void UnknownPrimitivePath([System.Runtime.CompilerServices.CallerMemberName]string reason=null)
    {
        if(active){unsupported++;firstUnknown??=reason;}
    }
    private static void Capture(GraphicsDevice d,Texture2D image,VertexPositionColorTexture a,VertexPositionColorTexture b,
        VertexPositionColorTexture c,int ord,int part)
    {
        if(!active)return;
        if(!IsSource(d)||!inScope||image==null){UnknownPrimitivePath(!IsSource(d)?"source_target_mismatch":!inScope?"primitive_outside_scope":"missing_texture");return;}
        Rectangle clip=d.RasterizerState.ScissorTestEnable?d.ScissorRectangle:SourceBounds;
        current.Add(new Triangle(new Key(scope,track,ord,part),image,d.SamplerStates[0],d.BlendState,clip,a,b,c,z,paintOrder++,paint));
    }
    private static bool IsSource(GraphicsDevice d)
    {
        var bindings=d.GetRenderTargets();
        return sourceTarget==null?bindings.Length==0:bindings.Length==1&&ReferenceEquals(bindings[0].RenderTarget,sourceTarget);
    }
    // XNAFont invokes SpriteBatch.DrawString for exactly one glyph, origin zero, no rotation/flip.
    // MonoGame 3.8.6.1 DrawString positions its first glyph using max(left bearing,0)+cropping.
    internal static void BitmapGlyph(GraphicsDevice device,SpriteFont font,System.Text.StringBuilder text,Vector2 position,Color tint,Vector2 scale,float depth)
    {
        if(!active)return;
        if(font==null||text==null||text.Length!=1){UnknownPrimitivePath("bitmap_font_non_single_glyph");return;}
        char c=text[0];SpriteFont.Glyph? found=null;
        foreach(var g in font.Glyphs)if(g.Character==c){found=g;break;}
        if(!found.HasValue&&font.DefaultCharacter.HasValue)foreach(var g in font.Glyphs)if(g.Character==font.DefaultCharacter.Value){found=g;break;}
        if(!found.HasValue){UnknownPrimitivePath("bitmap_font_glyph_missing");return;}
        var glyph=found.Value;
        Vector2 p=position+new Vector2((Math.Max(glyph.LeftSideBearing,0)+glyph.Cropping.X)*scale.X,glyph.Cropping.Y*scale.Y);
        Glyph(device,font.Texture,p,glyph.BoundsInTexture,tint,0,scale,depth);
    }
    internal static void Glyph(GraphicsDevice device,Texture2D texture,Vector2 position,Rectangle? source,Color tint,float rotation,Vector2 scale,float depth)
    {
        if(!active)return;
        if(!inScope||!IsSource(device)||texture==null){UnknownPrimitivePath(!inScope?"glyph_outside_scope":!IsSource(device)?"glyph_target_mismatch":"glyph_texture_missing");return;}
        // Exact SpriteBatch renderer input, in logical screen space. Preserve glyph texture source and transform.
        Graphics.TemporalSpriteState(out Matrix transform,out Rectangle clip,out BlendState blend,out SamplerState sampler,out bool orderKnown);
        if(!orderKnown){UnknownPrimitivePath("glyph_unknown_sort_order");return;}
        var r=source??texture.Bounds;float w=r.Width*scale.X,h=r.Height*scale.Y;
        float sn=MathF.Sin(rotation),cs=MathF.Cos(rotation);
        VertexPositionColorTexture V(float x,float y,float u,float v) {
            var q=Vector2.Transform(position+new Vector2(x*cs-y*sn,x*sn+y*cs),transform);
            return new VertexPositionColorTexture(new Vector3(q,0),tint,new Vector2(u*(1f/texture.Width),v*(1f/texture.Height)));
        }
        var a=V(0,0,r.Left,r.Top);var b=V(w,0,r.Right,r.Top);var c=V(0,h,r.Left,r.Bottom);var e=V(w,h,r.Right,r.Bottom);
        int ord=ordinal++;
        current.Add(new Triangle(new Key(scope,track,ord,0),texture,sampler,blend,clip,a,b,c,z,paintOrder++,paint));
        current.Add(new Triangle(new Key(scope,track,ord,1),texture,sampler,blend,clip,b,e,c,z,paintOrder++,paint));
    }
    internal static void Quad(GraphicsDevice d,Texture2D image,VertexPositionColorTexture[] v,int a,int b,int c,int e)
    {
        if(!active)return;
        if(a<0||e>=v.Length||b!=a+1||c!=b+1||e!=c+1){UnknownPrimitivePath("quad_index_layout");return;}
        int ord=ordinal++;
        Capture(d,image,v[a],v[b],v[c],ord,0);
        Capture(d,image,v[b],v[e],v[c],ord,1);
    }
    internal static void Tri(GraphicsDevice d,Texture2D image,VertexPositionColorTexture[] v,int a,int b,int c)
    {
        if(!active)return;
        if(a<0||c>=v.Length||b!=a+1||c!=b+1){UnknownPrimitivePath("triangle_index_layout");return;}
        Capture(d,image,v[a],v[b],v[c],ordinal++,0);
    }
    private static bool VertexCorresponds(VertexPositionColorTexture a,VertexPositionColorTexture b)
        => a.TextureCoordinate==b.TextureCoordinate&&a.Color==b.Color;
    private static Vector2 Delta(VertexPositionColorTexture previous,VertexPositionColorTexture current)
        => new Vector2(previous.Position.X-current.Position.X,previous.Position.Y-current.Position.Y);
    internal static Sample Match(Triangle a,Triangle b,bool hasPrevious)
    {
        string reason=null;
        if(a.Paint is PaintClass.Hud or PaintClass.Reactive or PaintClass.Unclassified or PaintClass.OccludedUi)reason="hud_or_reactive_material";
        else if(!hasPrevious)reason="new_or_ambiguous_primitive";
        else if(a.Key!=b.Key||!ReferenceEquals(a.Image,b.Image)||!ReferenceEquals(a.Sampler,b.Sampler)||!ReferenceEquals(a.Blend,b.Blend)||a.Clip!=b.Clip)
            reason="state_or_clip_changed";
        else if(!ReferenceEquals(a.Blend,BlendState.AlphaBlend)&&!ReferenceEquals(a.Blend,BlendState.Opaque))reason="unsupported_blend";
        else if(!VertexCorresponds(a.A,b.A)||!VertexCorresponds(a.B,b.B)||!VertexCorresponds(a.C,b.C))reason="uv_tint_or_alpha_changed";
        Vector2 da=Delta(b.A,a.A),db=Delta(b.B,a.B),dc=Delta(b.C,a.C);
        if(reason==null&&(da.LengthSquared()>128*128||db.LengthSquared()>128*128||dc.LengthSquared()>128*128))reason="large_discontinuity";
        // FSR independent geometric correspondence: material/tint/UV animation does not erase the actual displacement of the same observed polygon.
        // Same stable owner+generation+track+ordinal and same texture, sampler, blend are still mandatory; particle only with individual generation witness.
        bool weatherTile=a.Paint==PaintClass.Reactive&&a.Key.Scope.Owner is Board&&
            a.Key.Scope.StaticPart>0&&(a.Key.Scope.Kind==RenderObjectType.Fog||a.Key.Scope.Kind==RenderObjectType.Storm)&&a.Clip==b.Clip&&
            a.A.TextureCoordinate==b.A.TextureCoordinate&&a.B.TextureCoordinate==b.B.TextureCoordinate&&a.C.TextureCoordinate==b.C.TextureCoordinate;
        // Bottom UI can be covered by later scene paint (e.g. the rain over the
        // sun bank). When this occurs, keep that exact primitive in original
        // painter order. No guessed UI motion: only exact unchanged vertices and
        // material from the previous real paint can provide zero motion.
        bool staticOccludedUi=a.Paint==PaintClass.OccludedUi&&b.Paint==PaintClass.OccludedUi&&
            a.Key.Scope.Kind==RenderObjectType.BottomUi&&a.Clip==b.Clip&&
            a.A.Position==b.A.Position&&a.B.Position==b.B.Position&&a.C.Position==b.C.Position&&
            VertexCorresponds(a.A,b.A)&&VertexCorresponds(a.B,b.B)&&VertexCorresponds(a.C,b.C);
        bool geometry=(a.Paint==PaintClass.Scene||a.Paint==PaintClass.Reactive&&a.Key.Scope.Owner is TodParticle||weatherTile||staticOccludedUi)&&hasPrevious&&
            a.Key==b.Key&&ReferenceEquals(a.Image,b.Image)&&ReferenceEquals(a.Sampler,b.Sampler)&&ReferenceEquals(a.Blend,b.Blend)&&
            (ReferenceEquals(a.Blend,BlendState.AlphaBlend)||ReferenceEquals(a.Blend,BlendState.Opaque))&&
            da.LengthSquared()<=128*128&&db.LengthSquared()<=128*128&&dc.LengthSquared()<=128*128;
        return reason==null ? new Sample(a,b,da,db,dc,true,null,true,da,db,dc) : new Sample(a,b,default,default,default,false,reason,
            geometry,geometry?da:default,geometry?db:default,geometry?dc:default);
    }
    // Called only while the original 800x480 scene capture is active, before End.
    // The raw original capture was drawn already, so leave its pixels untouched.
    // A continuous widened opaque backdrop replaces just the witnessed pair in
    // scaled/jittered replay. All other primitives retain their 800x480 clips.
    // The raw copy gets a separately clipped view of that same pair.
    internal static bool TryExtendOpaqueBackdrop(Texture2D image,Rectangle imageRegion,int sourceX,int top,int width,
        out Rectangle strip,out SamplerState sampler,out string reason)
    {
        strip=Rectangle.Empty;sampler=null;reason=null;
        if(!active||sourceTarget==null||SourceBounds!=new Rectangle(0,0,WideBackdropMath.BaseW,WideBackdropMath.H)||
            image==null||image.IsDisposed){reason="capture_state";return false;}
        int firstIndex=-1,secondIndex=-1;
        for(int i=0;i<current.Count;i++){
            var t=current[i];
            if(t.Key.Scope.Kind!=RenderObjectType.Backdrop||!ReferenceEquals(t.Image,image))continue;
            if(firstIndex==-1)firstIndex=i;else if(secondIndex==-1)secondIndex=i;else {reason="extra_backdrop_draw";return false;}
        }
        if(firstIndex<0||secondIndex!=firstIndex+1){reason="backdrop_pair_missing";return false;}
        var a=current[firstIndex];var b=current[secondIndex];
        var bounds=SourceBounds;
        if(!a.Clip.Contains(bounds)||!b.Clip.Contains(bounds)||a.Paint!=PaintClass.Scene||b.Paint!=PaintClass.Scene||
           !a.Key.Scope.Prepass||a.Key.Scope!=b.Key.Scope||a.Key.Track!=b.Key.Track||
           a.Key.Ordinal!=b.Key.Ordinal||a.Key.Part!=0||b.Key.Part!=1||!WideBackdropOpacity.SupportedSampler(a.Sampler,image)||
           !ReferenceEquals(a.Sampler,b.Sampler)||!ReferenceEquals(a.Blend,b.Blend)||
           !ReferenceEquals(a.Blend,BlendState.AlphaBlend)){
            reason="backdrop_draw_state_or_clip";return false;
        }
        if(!WideBackdropMath.TryExtend(a.A,a.B,a.C,b.A,b.B,b.C,imageRegion,image.Width,image.Height,
             sourceX,top,width,out var tr,out var br,out strip,out reason)){return false;}
        // All original GPU viewport clips are effectively at most 800x480. Clamp
        // the recorded clips too, so later replay on an expanded target can never
        // reveal offscreen enemy objects or move UI into the decorative extension.
        for(int i=0;i<current.Count;i++){
            var t=current[i];
            current[i]=t with {Clip=Rectangle.Intersect(t.Clip,bounds)};
        }
        // A split at x=799.5 with a scissor at x=800 produces a moving
        // black column under fractional scaling / jitter. The backdrop is
        // fully opaque and has proven continuous real UVs, so use one pair,
        // no interior clip. Other draws are still clipped to the original
        // viewport. Raw capture preserves the original exact 800 columns.
        var wideClip=new Rectangle(0,0,width,WideBackdropMath.H);
        current[firstIndex]=a with {B=tr,Clip=wideClip};
        current[secondIndex]=b with {A=tr,B=br,Clip=wideClip};
        wideBackdropFirst=firstIndex;
        // Alpha is meaningful only for complete, source-over painting.
        // If any draw is unknown or uses another blend, do not reinterpret
        // its last source column. The raw game remains the fallback.
        wideEdgeComposite=unsupported==0;
        foreach(var t in current)if(!ReferenceEquals(t.Blend,BlendState.AlphaBlend)){wideEdgeComposite=false;break;}
        sampler=a.Sampler;
        return true;
    }
    private static void PreserveOccludedBottomUi()
    {
        // The game deliberately paints BottomUi before fog/weather/world in
        // several modes. It is not always a late HUD. Work backwards so a
        // promoted primitive becomes part of the subsequent world overlap
        // set for any earlier BottomUi primitive. Leave all other HUD,
        // flash and modal ordering to the existing separation rejection.
        laterWorldBounds.Clear();
        int logicalWidth=wideBackdropFirst>=0?current[wideBackdropFirst].Clip.Right:800;
        int first=-1;Rectangle earlyUiBounds=Rectangle.Empty;
        for(int i=0;i<current.Count;i++){
            var t=current[i];
            if(t.Paint!=PaintClass.Hud||t.Key.Scope.Kind!=RenderObjectType.BottomUi)continue;
            var b=TemporalColorRenderer.Bounds(t,logicalWidth);
            if(b.Width<=0||b.Height<=0)continue;
            if(first<0){first=i;earlyUiBounds=b;}
            else earlyUiBounds=Rectangle.Union(earlyUiBounds,b);
        }
        if(first<0)return;
        // Only later world rectangles potentially intersecting any early
        // BottomUi are retained; reuse storage between frames. No world × world scans.
        for(int i=current.Count-1;i>=first;i--){
            var t=current[i];
            var area=TemporalColorRenderer.Bounds(t,logicalWidth);
            if(area.IsEmpty||area.Width<=0||area.Height<=0||!area.Intersects(earlyUiBounds))continue;
            if(t.Paint==PaintClass.Hud){
                if(t.Key.Scope.Kind!=RenderObjectType.BottomUi)continue;
                bool covered=false;
                foreach(var world in laterWorldBounds)if(world.Intersects(area)){covered=true;break;}
                if(!covered)continue;
                t=t with {Paint=PaintClass.OccludedUi};current[i]=t;
            }
            laterWorldBounds.Add(area);
        }
        laterWorldBounds.Clear();
    }
    internal static void End()
    {
        if(!active)return;
        active=false;
        PreserveOccludedBottomUi();
        lookup.Clear();duplicateKeys.Clear();
        if(canMatch)foreach(var t in previous)if(!lookup.TryAdd(t.Key,t))duplicateKeys.Add(t.Key);
        // Duplicate keys in current frame are ambiguous too. Do not guess ordinal correspondence.
        var seen=new HashSet<Key>();
        foreach(var t in current)if(!seen.Add(t.Key))duplicateKeys.Add(t.Key);
        for(int i=0;i<current.Count;i++){
            var t=current[i];
            bool match=lookup.TryGetValue(t.Key,out var prior)&&!duplicateKeys.Contains(t.Key);
            var s=Match(t,prior,match);samples.Add(s);
            if(wideBackdropFirst>=0&&(i==wideBackdropFirst||i==wideBackdropFirst+1)){
                // Used only to compose the raw original capture at logical 1:1.
                // World/depth/motion replay instead uses the seamless full pair.
                int edge=WideBackdropMath.BaseW-(wideEdgeComposite?1:0);
                var strip=new Rectangle(edge,0,t.Clip.Width-edge,WideBackdropMath.H);
                wideStripSamples.Add(s with {Current=t with {Clip=strip}});
            }
        }

        lastBoard=board;previousTick=board.mMainCounter;(current,previous)=(previous,current);
    }
    internal static void Reset(){active=false;board=null;lastBoard=null;sourceTarget=null;current.Clear();previous.Clear();samples.Clear();wideStripSamples.Clear();wideBackdropFirst=-1;wideEdgeComposite=false;}
}
#endif
