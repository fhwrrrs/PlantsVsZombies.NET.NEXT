using System;
using System.IO;
using System.Linq;
using System.Diagnostics;
using System.Reflection;
using System.Security.Cryptography;
using System.Text.Json;
using Lawn;
using Sexy;
using Microsoft.Xna.Framework;

// QA only: actual native menu and normal save API on a fresh temporary profile.
// No production protocol, no arbitrary path commands, no player save access.
class NativeSaveRingQa:Sexy.Main {
    const GameMode Mode=GameMode.SurvivalEndlessStage3;
    record RingEntry(byte[] Bytes,string Hash,int Profile,int Mode);
    readonly RingEntry[] ring=new RingEntry[5];
    readonly Stopwatch watch=Stopwatch.StartNew();
    string root;long next,leaveSeen=-1,continueSeen=-1;bool named,ready;int activeCount,leaveCount,continueCount;
    Board lastActive;
    static string Hash(byte[] bytes)=>Convert.ToHexString(SHA256.HashData(bytes));
    static void Main(string[] args){
        if(args.Length!=1)throw new Exception("new disposable profile required");
        string root=Path.GetFullPath(args[0]);
        string temp=Path.GetFullPath(Path.GetTempPath()).TrimEnd(Path.DirectorySeparatorChar)+Path.DirectorySeparatorChar+"pvz-native-save-ring-";
        if(!root.StartsWith(temp,StringComparison.Ordinal)||Directory.Exists(root)||File.Exists(root))throw new Exception("fresh dedicated temporary save ring profile required");
        using var g=new NativeSaveRingQa{root=root,mGameConfig=new LawnGameConfig{mIronpythonEnabled=false,mStoragePath=root}};
        var t=typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.GameBridge",true);
        if(!(bool)t.GetMethod("StartPrivateAvzV2",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,new object[]{root}))throw new Exception("private disposable native profile required");
        g.Run();
    }
    static void Click(LawnApp a,int x,int y){var wm=a.mWidgetManager;wm.MouseMove(x,y);wm.MouseDown(x,y,1);wm.MouseUp(x,y,1);}
    static void LogicalClick(LawnApp a,int x,int y){var p=a.mScreenScales.InvMapTouch(new CGPoint(x,y));Click(a,(int)p.x,(int)p.y);}
    static void WidgetClick(LawnApp a,Widget w){var p=w.GetAbsPos();Click(a,(int)p.x+w.mWidth/2,(int)p.y+w.mHeight/2);}
    static object Observe(Board b)=>new {tick=b.mMainCounter,sun=b.mSunMoney,wave=b.mCurrentWave,round=b.mChallenge.mSurvivalStage,
        plants=b.mPlants.Where(p=>!p.mDead&&!p.mSquished).Select(p=>new{type=(int)p.mSeedType,row=p.mRow+1,col=p.mPlantCol+1,hp=p.mPlantHealth}).OrderBy(p=>p.row).ThenBy(p=>p.col).ThenBy(p=>p.type).ToArray()};
    (object store,object normal,string full) SafeStore(LawnApp a){
        if(a.mBoard!=null||a.mGameScene!=GameScenes.Menu||a.GetDialogCount()!=0||a.mPlayerInfo==null)throw new Exception("ring operation requires true idle native main menu");
        var store=typeof(LawnApp).GetMethod("BoardSaveStoreFor",BindingFlags.Instance|BindingFlags.NonPublic).Invoke(a,new object[]{Mode});
        var normal=Enum.Parse(typeof(LawnApp).Assembly.GetType("Lawn.BoardSaveSource",true),"Normal");
        string full=Path.GetFullPath((string)store.GetType().GetMethod("PathFor",BindingFlags.Instance|BindingFlags.NonPublic).Invoke(store,new[]{normal}));
        string relative=Path.GetRelativePath(root,full);
        if(Path.IsPathRooted(relative)||relative.StartsWith(".."+Path.DirectorySeparatorChar,StringComparison.Ordinal)||relative==".."||Path.GetFileName(full)!=$"game{a.mPlayerInfo.mId}_{(int)Mode}.dat")throw new Exception("native slot outside authorized isolated profile or mode");
        for(string path=full;path!=root;path=Path.GetDirectoryName(path)){
            if(path==null)throw new Exception("path ancestry changed");
            if((File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0)throw new Exception("reparse link in native slot path");
        }
        if(store.GetType().GetMethod("Probe").Invoke(store,new[]{normal}).ToString()!="Present")throw new Exception("normal save missing/unreadable");
        return (store,normal,full);
    }
    void RingRequest(LawnApp a){
        string request=Path.Combine(root,"qa-ring-request"),response=Path.Combine(root,"qa-ring-response");
        if(!File.Exists(request))return;
        if(File.Exists(response))throw new Exception("test request overlap");
        string[] parts=File.ReadAllText(request).Trim().Split(' ',StringSplitOptions.RemoveEmptyEntries);File.Delete(request);
        if(parts.Length is <2 or >3||!int.TryParse(parts[1],out int slot)||slot<0||slot>=ring.Length)throw new Exception("malformed test ring request");
        var (store,normal,full)=SafeStore(a);
        byte[] Read()=>(byte[])store.GetType().GetMethod("Read").Invoke(store,new[]{normal});
        var before=Read();string beforeHash=Hash(before);string result;
        if(parts[0]=="capture"&&parts.Length==2){ring[slot]=new(before,beforeHash,(int)a.mPlayerInfo.mId,(int)Mode);result="captured";}
        else if(parts[0]=="restore"&&parts.Length==3){var entry=ring[slot];
            if(entry==null)result="missing-slot";
            else if(entry.Profile!=(int)a.mPlayerInfo.mId||entry.Mode!=(int)Mode||entry.Hash!=parts[2]||Hash(entry.Bytes)!=entry.Hash)result="hash-or-identity-mismatch";
            else{
                store.GetType().GetMethod("Write").Invoke(store,new object[]{normal,entry.Bytes});
                if(Hash(Read())!=entry.Hash)throw new Exception("native atomic save replacement differs");
                result="restored";
            }
        }else throw new Exception("unsupported ring command");
        string afterHash=Hash(Read());if(result!="restored"&&afterHash!=beforeHash)throw new Exception("rejected/capture changed native normal file");
        var evidence=new {result,slot,before=beforeHash,after=afterHash,size=Read().Length,mode=(int)Mode,profile=(int)a.mPlayerInfo.mId,boardAbsent=a.mBoard==null};
        string json=JsonSerializer.Serialize(evidence);File.WriteAllText(response+".tmp",json);File.Move(response+".tmp",response);Console.WriteLine("RINGQA "+json);
    }
    protected override void Update(GameTime t){
        base.Update(t);var a=GlobalStaticVars.gLawnApp;if(a==null)return;
        if(watch.Elapsed.TotalMinutes>4){Exit();return;}
        if(ready&&a.mGameScene==GameScenes.Playing&&a.mBoard!=null&&a.GetDialogCount()==0&&!ReferenceEquals(lastActive,a.mBoard)){
            if(a.mGameMode!=Mode||!a.mBoard.StageHasPool())throw new Exception("wrong native mode");
            lastActive=a.mBoard;activeCount++;Console.WriteLine("RINGQA ACTIVE "+activeCount+" "+JsonSerializer.Serialize(Observe(a.mBoard)));
        }
        if(ready&&a.GetDialog(22) is LawnDialog leave&&leave.mLawnYesButton is {mVisible:true,mDisabled:false} yes){
            if(leaveSeen<0){leaveSeen=watch.ElapsedMilliseconds;Console.WriteLine("RINGQA native leave prompt observed");}
            else if(watch.ElapsedMilliseconds-leaveSeen>=500){WidgetClick(a,yes);leaveSeen=long.MaxValue;leaveCount++;Console.WriteLine("RINGQA native leave clicked "+leaveCount);}
        }else leaveSeen=-1;
        if(ready&&a.GetDialog(37) is LawnDialog cont){
            if(continueSeen<0){continueSeen=watch.ElapsedMilliseconds;continueCount++;if(a.mBoard==null)throw new Exception("continue preview missing");Console.WriteLine("RINGQA LOADED "+continueCount+" "+JsonSerializer.Serialize(Observe(a.mBoard)));}
            else if(watch.ElapsedMilliseconds-continueSeen>=500){var btn=(Widget)cont.GetType().GetField("mContinueButton",BindingFlags.Instance|BindingFlags.Public).GetValue(cont);WidgetClick(a,btn);continueSeen=long.MaxValue;Console.WriteLine("RINGQA native Continue clicked "+continueCount);}
        }else continueSeen=-1;
        if(ready&&a.mGameScene==GameScenes.Menu&&a.mBoard==null&&a.GetDialogCount()==0){RingRequest(a);return;}
        if(ready||watch.ElapsedMilliseconds<next)return;next=watch.ElapsedMilliseconds+400;
        if(a.mGameScene==GameScenes.Loading)LogicalClick(a,401,437);
        else if(a.mGameScene==GameScenes.Menu&&a.GetDialogCount()!=0&&a.mPlayerInfo==null){if(!named)foreach(char c in "RingQA")a.mWidgetManager.KeyChar(new SexyChar(c));named=true;LogicalClick(a,389,380);}
        else if(a.mGameScene==GameScenes.Menu&&a.GetDialogCount()==0&&a.mPlayerInfo!=null){
            a.mPlayerInfo.mFinishedAdventure=1;a.mPlayerInfo.mHasUnlockedSurvivalMode=true;a.mPlayerInfo.mPurchases[21]=4;for(int i=0;i<10;i++)a.mPlayerInfo.mChallengeRecords[i]=10;a.mGameSelector.SyncProfile(true);
            ready=true;File.WriteAllText(Path.Combine(root,"qa-profile-ready"),"disposable unlocked profile");Console.WriteLine("RINGQA profile ready");
        }
    }
}
