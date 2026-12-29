#if PVZ_REPLAY_QA
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text.Json;
using Lawn;
using Sexy;
using Microsoft.Xna.Framework;

// A disposable test driver only. Live and viewer are independent OS processes.
// No shipping SDK commands, real player profile, or script access to checkpoints.
partial class MaintenanceSmoke
{
    string viewerRole,viewerRoot;
    int viewerStage,viewerRequestId,viewerRequestIndex;
    Board heldBoard;
    object heldEffect;
    Checkpoint heldCheckpoint;
    RandomNumbers.QaCheckpoint heldRng;
    int heldSunCount;
    long heldSince;
    readonly List<object> viewerDrawProofs=new();
    string VPath(string name)=>Path.Combine(viewerRoot,name);
    void InitViewer()
    {
        viewerRole=Environment.GetEnvironmentVariable("PVZ_REPLAY_VIEWER_ROLE");
        if(viewerRole==null)return;
        if(viewerRole is not ("live" or "viewer" or "interactive")||replayQaRoot==null||
            RandomNumbers.QaCaptureVisual()!=null)throw new InvalidOperationException("isolated viewer requires single RNG stream");
        viewerRoot=Path.GetFullPath(Environment.GetEnvironmentVariable("PVZ_REPLAY_VIEWER_DIR")??throw new InvalidOperationException("missing viewer temp root"));
        if(!Directory.Exists(viewerRoot)||!File.Exists(VPath("isolated-qa-token"))||viewerRoot==replayQaRoot)
            throw new InvalidOperationException("invalid isolated viewer directory");
    }
    static void AtomicText(string path,string text)
    {
        File.WriteAllText(path+".tmp",text);
        File.Move(path+".tmp",path,true);
    }
    bool ViewerHoldDraw()=>viewerRole=="live"&&viewerStage==1;
    bool ViewerBefore()
    {
        if(viewerRole=="live"&&viewerStage==1)
        {
            if(!File.Exists(VPath("viewer.done.json"))||!File.Exists(VPath("live.resume.request")))return true;
            var app=GlobalStaticVars.gLawnApp;
            var after=Capture(app.mBoard,"held-resume");
            bool sameBoard=ReferenceEquals(heldBoard,app.mBoard),sameEffect=ReferenceEquals(heldEffect,app.mEffectSystem);
            var actual=RandomNumbers.QaCapture();
            bool sameRng=actual.Seed==heldRng.Seed&&actual.Reseeds==heldRng.Reseeds&&actual.Calls==heldRng.Calls&&ReferenceEquals(heldRng.Tail,actual.Tail);
            bool sameBytes=after.data.AsSpan().SequenceEqual(heldCheckpoint.data),sameSemantic=after.semantic==heldCheckpoint.semantic;
            if(!sameBoard||!sameEffect||!sameRng||!sameBytes||!sameSemantic)throw new InvalidOperationException("independent playback altered Live");
            AtomicText(VPath("live.resume.json"),JsonSerializer.Serialize(new{
                pid=Environment.ProcessId,sameBoard,sameEffect,sameRng,sameBytes,sameSemantic,
                tick=after.tick,boardSha256=Sha(after.data),rngCalls=actual.Calls,visualSplit=false,heldWallMs=Environment.TickCount64-heldSince}));
            viewerStage=2;
            return false;
        }
        if(viewerRole=="interactive"&&viewerStage>=1)
        {
            if(viewerStage==1&&File.Exists(VPath("view.request.json")))
            {
                using var req=JsonDocument.Parse(File.ReadAllText(VPath("view.request.json")));
                int id=req.RootElement.GetProperty("id").GetInt32(),index=req.RootElement.GetProperty("index").GetInt32();
                if(id==viewerRequestId)return true;
                if(id!=viewerRequestId+1||index<0)throw new InvalidOperationException("unordered historical viewer request");
                viewerRequestId=id;viewerRequestIndex=index;viewerDrawProofs.Clear();ViewerLoad("frame");viewerStage=2;
            }
            return true;
        }
        if(viewerRole=="viewer")
        {
            if(viewerStage==1)
            {
                if(!File.Exists(VPath("history.ready.json")))return true;
                ViewerLoad("A");
                viewerStage=2;
                return true;
            }
            if(viewerStage==3){ViewerLoad("B");viewerStage=4;return true;}
            if(viewerStage>=2)return true;
        }
        return false;
    }
    bool ViewerAfter(LawnApp app)
    {
        Board b=app.mBoard;
        if(viewerRole=="live")
        {
            if(viewerStage==0)
            {
                if(replayA==null&&b.mMainCounter>=5)replayA=Capture(b,"A");
                if(replayB==null&&b.mMainCounter>=30)replayB=Capture(b,"B");
                if(replayA!=null&&replayB!=null&&b.mSunCountDown==1&&File.Exists(VPath("live.request")))
                {
                    heldBoard=b;heldEffect=app.mEffectSystem;heldSunCount=b.mNumSunsFallen;
                    heldCheckpoint=Capture(b,"held-live");heldRng=RandomNumbers.QaCapture();
                    // Write actual native history only to the private temporary controller directory.
                    foreach(var c in new[]{replayA,replayB})
                    {
                        File.WriteAllBytes(VPath(c.name+".dat"),c.data);
                        AtomicText(VPath(c.name+".json"),JsonSerializer.Serialize(new{c.name,c.tick,c.semantic,sha=Sha(c.data)}));
                    }
                    viewerStage=1;heldSince=Environment.TickCount64;
                    AtomicText(VPath("history.ready.json"),JsonSerializer.Serialize(new{
                        pid=Environment.ProcessId,tick=b.mMainCounter,hash=Sha(heldCheckpoint.data),rngCalls=heldRng.Calls}));
                    return true;
                }
            }
            else if(viewerStage==2)
            {
                if(b.mMainCounter!=heldCheckpoint.tick+1||b.mNumSunsFallen!=heldSunCount+1)
                    throw new InvalidOperationException("expected natural continuation on next tick");
                var now=RandomNumbers.QaCapture();
                var extension=new Stack<RandomNumbers.QaCall>();
                var pointer=now.Tail;
                while(pointer!=null&&!ReferenceEquals(pointer,heldRng.Tail)){extension.Push(pointer);pointer=pointer.Previous;}
                if(!ReferenceEquals(pointer,heldRng.Tail)||now.Calls!=heldRng.Calls+extension.Count||now.Seed!=heldRng.Seed||
                    now.Reseeds!=heldRng.Reseeds||extension.Count==0)throw new InvalidOperationException("Live RNG journal not continued directly");
                // Verify the actual appended operations against a second independent
                // System.Random replay of the unchanged original single stream.
                var all=new Stack<RandomNumbers.QaCall>();
                for(var p=heldRng.Tail;p!=null;p=p.Previous)all.Push(p);
                var reference=new Random(heldRng.Seed);
                long Next(RandomNumbers.QaCall q)=>q.Method switch{0=>reference.Next(),1=>reference.Next(q.Argument),
                    2=>BitConverter.SingleToInt32Bits((float)reference.NextDouble()*BitConverter.Int32BitsToSingle(q.Argument)),
                    _=>throw new InvalidOperationException("invalid recorded RNG method")};
                foreach(var q in all)if(Next(q)!=q.Result)throw new InvalidOperationException("original RNG history mismatch");
                foreach(var q in extension)if(Next(q)!=q.Result)throw new InvalidOperationException("native next-tick RNG mismatch");
                AtomicText(VPath("live.done.json"),JsonSerializer.Serialize(new{
                    pid=Environment.ProcessId,heldTick=heldCheckpoint.tick,result=SunEvent(b),
                    sameBoard=ReferenceEquals(heldBoard,b),sameEffect=ReferenceEquals(heldEffect,app.mEffectSystem),
                    actualCalls=extension.Count,allAppendedCallsMatched=true,visualSplit=false}));
                viewerStage=3;
            }
        }
        else if((viewerRole is "viewer" or "interactive")&&viewerStage==0)
        {
            viewerStage=1;
            AtomicText(VPath("viewer.waiting.json"),JsonSerializer.Serialize(new{pid=Environment.ProcessId,tick=b.mMainCounter}));
            return true;
        }
        return false;
    }
    void ViewerLoad(string name)
    {
        var doc=JsonDocument.Parse(File.ReadAllText(VPath(name+".json")));
        int tick=doc.RootElement.GetProperty("tick").GetInt32();
        bool fullProjection=doc.RootElement.TryGetProperty("semantic",out var projected);
        string expected=fullProjection?projected.GetString():null;
        byte[] bytes=File.ReadAllBytes(VPath(name+".dat"));
        if(bytes.Length>2*1024*1024||Sha(bytes)!=doc.RootElement.GetProperty("sha").GetString())throw new InvalidOperationException("history bytes mismatch");
        var app=GlobalStaticVars.gLawnApp;
        var make=typeof(LawnApp).GetMethod("MakeNewBoard",BindingFlags.Instance|BindingFlags.NonPublic,null,new[]{typeof(bool)},null);
        make.Invoke(app,new object[]{true});
        var load=typeof(Board).GetMethod("TryLoadBoardBytes",BindingFlags.Instance|BindingFlags.NonPublic);
        object[] args={bytes,null};
        if(!(bool)load.Invoke(app.mBoard,args))throw new InvalidOperationException("native independent viewer load failed: "+args[1]);
        app.mBoardResult=BoardResult.None;
        bool sunflower=app.mBoard.mPlants.Any(p=>!p.mDead&&p.mRow==0&&p.mPlantCol==0&&p.mSeedType==SeedType.Sunflower);
        bool same=fullProjection?Semantic(app.mBoard)==expected:
            doc.RootElement.GetProperty("sun").GetInt32()==app.mBoard.mSunMoney&&
            doc.RootElement.GetProperty("wave").GetInt32()==app.mBoard.mCurrentWave&&
            doc.RootElement.GetProperty("sunflower").GetBoolean()==sunflower;
        if(app.mBoard.mMainCounter!=tick||!same)throw new InvalidOperationException("native independent viewer semantic mismatch");
        viewerDrawProofs.Add(new{name,tick,sha=Sha(bytes),sameSemantic=true,fullProjection,visibleSunflowerAtR1C1=sunflower});
    }
    void ViewerDraw()
    {
        if(viewerRole is not ("viewer" or "interactive")||viewerStage is not (2 or 4))return;
        int w=GraphicsDevice.PresentationParameters.BackBufferWidth,h=GraphicsDevice.PresentationParameters.BackBufferHeight;
        if(w<1||h<1||w*h>4_000_000)throw new InvalidOperationException("invalid viewer extent");
        var colors=new Color[w*h];GraphicsDevice.GetBackBufferData(colors);
        var pixels=new byte[colors.Length*4];
        for(int i=0;i<colors.Length;i++){pixels[i*4]=colors[i].R;pixels[i*4+1]=colors[i].G;pixels[i*4+2]=colors[i].B;pixels[i*4+3]=colors[i].A;}
        int unique=colors.Distinct().Take(100).Count();
        if(unique<100)throw new InvalidOperationException("blank viewer frame");
        if(viewerRole=="interactive")
        {
            using var loaded=JsonDocument.Parse(JsonSerializer.Serialize(viewerDrawProofs.Single()));
            AtomicText(VPath("view.result.json"),JsonSerializer.Serialize(new{
                id=viewerRequestId,index=viewerRequestIndex,pid=Environment.ProcessId,tick=GlobalStaticVars.gLawnApp.mBoard.mMainCounter,
                sha=loaded.RootElement.GetProperty("sha").GetString(),sameSemantic=loaded.RootElement.GetProperty("sameSemantic").GetBoolean(),
                sunflower=loaded.RootElement.GetProperty("visibleSunflowerAtR1C1").GetBoolean(),w,h,unique,pixelSha256=Sha(pixels)}));
            viewerStage=1;return;
        }
        viewerDrawProofs.Add(new{draw=viewerStage==2?"A":"B",tick=GlobalStaticVars.gLawnApp.mBoard.mMainCounter,w,h,unique,pixelSha256=Sha(pixels)});
        if(viewerStage==4)
        {
            AtomicText(VPath("viewer.done.json"),JsonSerializer.Serialize(new{pid=Environment.ProcessId,records=viewerDrawProofs}));
            viewerStage=5;
        }
        else viewerStage=3;
    }
}
#endif
