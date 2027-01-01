#if PVZ_MACHINE_CONTROL
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Linq;
using System.Text.Json;
using System.Threading;
using Sexy;

namespace Lawn.MachineControl;

// Regular game-loop-only control, never owns/accelerates the native clock.
// One snapshot lease and at most one immediate action on the game thread.
// No background evaluator, injected input, network, save manipulation, or Z API.
internal sealed partial class LiveBridge
{
    internal static LiveBridge Instance {get;private set;}
    internal static bool ControlRun {get;private set;}
    private readonly StdioChannel wire=new();
    private const int MaxAgeTicks=300, MaxAgeMs=3000, MinActionTicks=15, MinActionMs=120;
    private const int MaxPlants=256,MaxZombies=256,MaxCoins=128,ScanLimit=4096;
    private long epoch=1,serial;
    private Board board;
    private GameScenes scene;
    private GameMode mode;
    private bool paused,cheating;
    private int modal,deckCount,deckPhase,prevTick=-1;
    private bool ai;
    private string ownership="human-initial";
    private long leaseId,leaseEpoch,leaseStamp,lastActionStamp;
    private int leaseAppTick,lastActionTick=int.MinValue/2;
    private Dictionary<int,ActionSpec> actions=new();
    private sealed record ActionSpec(int id,string kind,int slot=0,int row=0,int col=0,int coinId=-1,int type=-1,int plantId=-1,int targetRow=0);
    private sealed record PublicPlant(int id,int type,int row,int col,int hp,bool asleep,int imitates);
    private sealed record PublicZombie(int id,int type,int row,float x,float y,int hp);
    private sealed record PublicSeed(int slot,int type,int imitates,string name,bool ready,int cooldown);
    private sealed record SpecialDrop(int id,int type,string name,float x,float y,bool levelReward,string reason);
    private static SpecialDrop Special(Coin c)=>new(c.ControlId,(int)c.mType,c.mType.ToString(),c.mPosX,c.mPosY,c.IsLevelAward(),
        c.IsLevelAward()?"requires-award-phase-and-explicit-collection":"interactive-drop-not-ordinary");
    private sealed record PublicCoin(int slot,int id,int type,string name,float x,float y);
    private sealed record PublicMower(int row,int state,float x);
    internal static bool Start()
    {
        if(!Console.IsInputRedirected||!Console.IsOutputRedirected)return false;
        var live=new LiveBridge();Instance=live;ControlRun=true;
        new Thread(()=>live.wire.Run(Console.In,Console.Out,"PVZLIVE1 ")){IsBackground=true,Name="PvZ live AI stdio"}.Start();
        return true;
    }
    private void Invalidate(){leaseId=0;actions.Clear();}
    internal void HumanInput(string why="physical-input")
    {
        if(!ai)return;
        ai=false;ownership=why;epoch++;Invalidate();
    }
    private static bool SafeMode(LawnApp app)=>!app.mEasyPlantingCheat&&!app.mTodCheatKeys&&!GlobalStaticVars.gFastMo&&!GlobalStaticVars.gSlowMo;
    private static bool Supported(LawnApp app)=>app.IsAdventureMode()||app.IsQuickPlayMode()||app.IsSurvivalMode();
    private static bool Dragging(LawnApp app)=>app.mWidgetManager is not {mActualDownButtons:0,mDownButtons:0,mLastDownWidget:null};
    private static bool Active(LawnApp app)=>SafeMode(app)&&GameBridge.Active(app)&&app.GetDialogCount()==0;
    private static bool Award(LawnApp app)=>SafeMode(app)&&Supported(app)&&app.mGameScene==GameScenes.Playing&&app.mBoard is {mPaused:false,mTimeStopCounter:0} b&&b.HasLevelAwardDropped()&&app.GetDialogCount()==0;
    private static bool Paused(LawnApp app)=>SafeMode(app)&&Supported(app)&&app.mGameScene==GameScenes.Playing&&app.mBoard is {mPaused:true}&&app.GetDialogCount()==1&&app.GetDialog(19)!=null;
    private static bool Chooser(LawnApp app)=>SafeMode(app)&&Supported(app)&&app.mGameScene==GameScenes.LevelIntro&&app.mSeedChooserScreen is {} c&&ReferenceEquals(c.mBoard,app.mBoard)&&app.mPlayerInfo!=null;
    private static bool Title(LawnApp app)=>SafeMode(app)&&app.mGameScene==GameScenes.Loading&&app.mTitleScreen is {mLoadingThreadComplete:true,mStartButton:{mDisabled:false,mVisible:true}}&&app.GetDialogCount()==0;
    private static bool Profile(LawnApp app)=>SafeMode(app)&&app.mGameScene==GameScenes.Menu&&app.mPlayerInfo==null&&app.GetDialogCount()==1&&app.GetDialog(30) is NewUserDialog d&&string.IsNullOrEmpty(d.GetName());
    private void ObserveIdentity(LawnApp app)
    {
        var b=app.mBoard;var chooser=app.mSeedChooserScreen;
        int count=chooser?.mSeedsInBank??-1,phase=chooser==null?-1:(int)chooser.mChooseState;
        bool p=b?.mPaused??false,c=!SafeMode(app);
        int currentTick=b?.mMainCounter??-1,d=app.GetDialogCount();
        if(!ReferenceEquals(board,b)||scene!=app.mGameScene||mode!=app.mGameMode||paused!=p||modal!=d||deckCount!=count||deckPhase!=phase||cheating!=c||(b!=null&&currentTick<prevTick))
        {epoch++;Invalidate();}
        board=b;scene=app.mGameScene;mode=app.mGameMode;paused=p;modal=d;deckCount=count;deckPhase=phase;cheating=c;prevTick=currentTick;
        if(c)HumanInput("unsupported-cheat-or-speed-mode");
    }
    internal void BeforeUpdate(LawnApp app)
    {
        if(wire.Ended){HumanInput("controller-disconnected");Invalidate();Instance=null;return;}
        ObserveIdentity(app);
        wire.Poll(line=>{
            try{return Request(app,line);}
            catch(Exception ex){HumanInput("controller-error");Invalidate();Console.Error.WriteLine("PVZ live control error: "+ex.GetType().Name);return Err("controller-error");}
        });
    }
    private static bool Num(string s,out int n)=>int.TryParse(s,NumberStyles.None,CultureInfo.InvariantCulture,out n);
    private static bool Long(string s,out long n)=>long.TryParse(s,NumberStyles.None,CultureInfo.InvariantCulture,out n);
    private static object Err(string e)=>new {ok=false,error=e};
    private bool Fresh(LawnApp app)=>leaseId>0&&leaseEpoch==epoch&&app.mAppCounter>=leaseAppTick&&
        (long)app.mAppCounter-leaseAppTick<=MaxAgeTicks&&Stopwatch.GetElapsedTime(leaseStamp).TotalMilliseconds<=MaxAgeMs;
    private bool Throttled(LawnApp app)=>((long)app.mAppCounter-lastActionTick<MinActionTicks)||
        (lastActionStamp!=0&&Stopwatch.GetElapsedTime(lastActionStamp).TotalMilliseconds<MinActionMs);
    private object Request(LawnApp app,string line)
    {
        var a=line.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        if(a.Length==1&&a[0]=="hello")return new {ok=true,protocol="pvzlive1",clock="ordinary-realtime",maxAgeTicks=MaxAgeTicks,maxAgeMs=MaxAgeMs,minActionTicks=MinActionTicks,minActionMs=MinActionMs,training=false,actionMaskSize=723,owner=ai?"ai":"human"};
        if(a.Length==2&&a[0]=="control"&&a[1] is "ai" or "human")
        {
            if(a[1]=="ai"&&(!SafeMode(app)||Dragging(app)))return Err("cannot-take-control");
            ai=a[1]=="ai";ownership=ai?"operator-enabled":"operator-human";epoch++;Invalidate();
            return new {ok=true,owner=ai?"ai":"human",epoch,result="ownership-changed"};
        }
        if(a.Length==1&&a[0]=="state")return State(app);
        // Cancellation is observed before any later act. It cannot undo an
        // already executed ordinary action; no pending game action queue exists.
        if(a.Length==1&&a[0]=="cancel") {Invalidate();return new {ok=true,result="lease-cancelled"};}
        if(a.Length is not(4 or 5)||a[0]!="act"||!Long(a[1],out long e)||!Long(a[2],out long s)||!Num(a[3],out int id))return Err("invalid-command");
        if(!ai)return Err("human-control");
        if(e!=epoch)return Err("stale-epoch");
        if(s!=leaseId||s<=0)return Err("stale-snapshot");
        if(!Fresh(app)){Invalidate(); return Err("expired-snapshot");}
        if(!actions.TryGetValue(id,out var action))return Err("action-not-legal-in-snapshot");
        bool profile=action.kind=="create-profile";
        bool fire=action.kind=="fire-cob";int aim=DefaultAim;
        if(profile?(a.Length!=5||!ValidName(a[4])):fire?(a.Length==5&&(!a[4].StartsWith("c:",StringComparison.Ordinal)||!Num(a[4][2..],out aim)||aim<50||aim>950)):a.Length!=4)return Err("invalid-action-arguments");
        if(action.kind!="wait"&&Throttled(app))return Err("throttled");
        if(Dragging(app)){HumanInput("user-dragging");return Err("user-dragging");}
        // Consume every admitted action lease, including a native rejection.
        // Delayed/stale responses cannot be sent again against new observations.
        Invalidate();
        if(action.kind!="wait"){lastActionTick=app.mAppCounter;lastActionStamp=Stopwatch.GetTimestamp();}
        string result=Apply(app,action,profile?a[4]:null,aim);
        ObserveIdentity(app);
        bool success=result is "no-op" or "fired" or "planted" or "shoveled" or "collected" or "award-collected" or "paused" or "resumed" or "card-picked" or "card-removed" or "deck-started" or "menu-activated" or "title-continued" or "profile-created" or "adventure-started";
        return new {ok=success,executed=true,result,id,requestedEpoch=e,requestedSnapshot=s,epoch,tick=app.mBoard?.mMainCounter??-1,appTick=app.mAppCounter,owner=ai?"ai":"human"};
    }
    private static bool ValidName(string s)=>s.Length is >=1 and <=12&&s.All(c=>char.IsAsciiLetterOrDigit(c)||c=='-');
    private static int Rows(Board b)=>b.StageHas6Rows()?6:5;
    private static bool PlantVisible(Plant p,int rows)=>p!=null&&!p.mDead&&!p.mSquished&&p.mVisible&&p.mPlantHealth>0&&p.mOnBungeeState!=PlantOnBungeeState.RisingWithBungee&&p.mRow>=0&&p.mRow<rows&&p.mPlantCol>=0&&p.mPlantCol<9;
    private static bool ZombieVisible(Zombie z,int rows)=>z!=null&&z.mVisible&&!z.IsDeadOrDying()&&z.mBodyHealth>0&&z.IsOnBoard()&&(int)z.mZombieType>=0&&z.mRow>=0&&z.mRow<rows&&float.IsFinite(z.mPosX)&&z.mPosX>=0&&z.mPosX<800&&float.IsFinite(z.mPosY)&&z.mPosY>=0&&z.mPosY<600&&z.mZombieType!=ZombieType.Bungee&&z.mZombieType!=ZombieType.Boss&&z.mZombieHeight!=ZombieHeight.DraggedUnder&&z.mZombieHeight!=ZombieHeight.GettingBungeeDropped&&z.mZombiePhase is not(ZombiePhase.DiggerTunneling or ZombiePhase.DiggerTunnelingPauseWithoutAxe or ZombiePhase.DiggerRising or ZombiePhase.DiggerRiseWithoutAxe or ZombiePhase.SnorkelWalkingInPool or ZombiePhase.SnorkelIntoPool or ZombiePhase.SnorkelDownFromEat or ZombiePhase.SnorkelUpToEat or ZombiePhase.RisingFromGrave or ZombiePhase.DancerRising);
    internal static bool CoinVisible(Board b,Coin c)=>c!=null&&!c.mDead&&c.mVisible&&!c.mIsBeingCollected&&float.IsFinite(c.mPosX)&&float.IsFinite(c.mPosY)&&
        (c.mPosX+c.mWidth/2f)*Constants.S>=0&&(c.mPosX+c.mWidth/2f)*Constants.S<b.mWidth&&
        (c.mPosY+c.mHeight/2f)*Constants.S>=0&&(c.mPosY+c.mHeight/2f)*Constants.S<b.mHeight;
    private static bool CoinAllowed(Board b,Coin c)=>CoinVisible(b,c)&&GameBridge.LiveOrdinaryDrop(c);
    private static int SeedCode(SeedPacket p)=>p.mPacketType==SeedType.Imitater?48+(int)p.mImitaterType:(int)p.mPacketType;
    private static int SeedBase(SeedPacket p)=>(int)(p.mPacketType==SeedType.Imitater?p.mImitaterType:p.mPacketType);
    private static bool AllowedPlant(Board b,PlantReject.Table table,int slot,int row,int col,int code)
    {
        if(b.mCursorObject?.mCursorType!=CursorType.Normal||slot<1||slot>b.mSeedBank.mNumPackets||row<1||row>Rows(b)||col<1||col>9||!table.available)return false;
        var packet=b.mSeedBank.mSeedPackets[slot-1];
        if(packet==null||!packet.mVisible||!packet.CanPickUp()||SeedCode(packet)!=code)return false;
        var t=table.rows.FirstOrDefault(r=>r.type==SeedBase(packet));int cell=(row-1)*9+col-1;
        return t!=null&&cell<t.cells.Length&&t.cells[cell]=='0';
    }
    private object State(LawnApp app)
    {
        var b=app.mBoard;var legal=new Dictionary<int,ActionSpec>();
        menuView.Clear();
        void Add(ActionSpec a){if(ai)legal[a.id]=a;}
        object p=null,deck=null; bool complete=false;string phase="inactive";
        Add(new(0,"wait"));
        if(Title(app)){phase="title-ready";Add(new(930,"title-continue"));}
        else if(Profile(app)){phase="new-profile";Add(new(931,"create-profile"));}
        else if(DescribeMenu(app,Add,out var menuPhase))phase=menuPhase;
        else if(Paused(app)){phase="paused";Add(new(9101,"resume"));}
        else if(Chooser(app))
        {
            phase="chooser";deck=DeckControl.Request(app,"deckstate");var j=JsonSerializer.SerializeToElement(deck);
            if(j.TryGetProperty("ready",out var r)&&r.GetBoolean())
            {
                var selected=j.GetProperty("selected").EnumerateArray().ToArray();int slots=j.GetProperty("slots").GetInt32();
                if(selected.Length<slots)
                    foreach(var e in j.GetProperty("available").EnumerateArray())
                    {
                        int code=e.GetInt32();if(selected.Any(x=>x.GetProperty("seed").GetInt32()==code||code>=48&&x.GetProperty("seed").GetInt32()>=48))continue;
                        Add(new(800+code,"deck-pick",type:code));
                    }
                foreach(var e in selected)if(!e.GetProperty("locked").GetBoolean()&&e.GetProperty("settled").GetBoolean())
                {int slot=e.GetProperty("slot").GetInt32();Add(new(900+slot,"deck-remove",slot:slot,type:e.GetProperty("seed").GetInt32()));}
                if(selected.Length==slots)Add(new(920,"deck-start"));
            }
        }
        else if(Award(app))
        {
            phase="award-on-board";var award=b.mCoins.Take(ScanLimit).FirstOrDefault(c=>CoinVisible(b,c)&&c.IsLevelAward());
            if(award!=null)p=new {award=Special(award) with {reason="explicit-collect-award"}};
            if(award!=null)Add(new(921,"collect-award",coinId:award.ControlId,type:(int)award.mType));
        }
        else if(Active(app))
        {
            phase="playing";int rows=Rows(b);bool hidden=b.StageHasFog()||app.IsStormyNightLevel()||app.mGameMode==GameMode.ChallengeInvisighoul;
            var pv=b.mPlants.Take(ScanLimit).Where(x=>PlantVisible(x,rows)).Take(MaxPlants+1).ToArray();
            var zv=hidden?Array.Empty<Zombie>():b.mZombies.Take(ScanLimit).Where(x=>ZombieVisible(x,rows)).Take(MaxZombies+1).ToArray();
            var cv=b.mCoins.Take(ScanLimit).Where(x=>CoinAllowed(b,x)).Take(MaxCoins+1).ToArray();
            var special=b.mCoins.Take(ScanLimit).Where(c=>CoinVisible(b,c)&&!GameBridge.LiveOrdinaryDrop(c)).Take(MaxCoins+1).ToArray();
            bool cp=pv.Length>MaxPlants||b.mPlants.Count>ScanLimit,cz=!hidden&&(zv.Length>MaxZombies||b.mZombies.Count>ScanLimit),cc=cv.Length>MaxCoins||special.Length>MaxCoins||b.mCoins.Count>ScanLimit;
            var plants=pv.Take(MaxPlants).Select(x=>new PublicPlant(x.ControlId,(int)x.mSeedType,x.mRow+1,x.mPlantCol+1,x.mPlantHealth,x.mIsAsleep,(int)x.mImitaterType)).ToArray();
            var zombies=zv.Take(MaxZombies).Select(x=>new PublicZombie(x.ControlId,(int)x.mZombieType,x.mRow+1,x.mPosX,x.mPosY,x.mBodyHealth)).ToArray();
            var coins=cv.Take(MaxCoins).Select((x,i)=>new PublicCoin(i,x.ControlId,(int)x.mType,x.mType.ToString(),x.mPosX,x.mPosY)).ToArray();
            var clearColumns=OrdinaryGridVisibility.CaptureColumns(app,b);
            var cobs=pv.Take(MaxPlants).Where(p=>p.mSeedType==SeedType.Cobcannon&&SourceVisible(clearColumns,p)).Select(p=>new PublicCob(p.ControlId,p.mRow+1,p.mPlantCol+1,p.mState.ToString(),SourceReady(p),CobCooldownProjection.Observe(p))).ToArray();
            var mowers=b.mLawnMowers.Where(m=>!m.mDead&&m.mRow>=0&&m.mRow<6).Select(m=>new PublicMower(m.mRow+1,(int)m.mMowerState,m.mPosX)).ToArray();
            var seeds=b.mSeedBank.mSeedPackets.Take(Math.Min(10,b.mSeedBank.mNumPackets)).Select((x,i)=>x!=null&&x.mVisible&&b.mSeedBank.mVisible?
                new PublicSeed(i+1,SeedCode(x),(int)x.mImitaterType,x.mPacketType.ToString(),x.CanPickUp(),x.mRefreshing?Math.Max(0,x.mRefreshTime-x.mRefreshCounter):0):new PublicSeed(i+1,-1,-1,"hidden",false,0)).ToArray();
            bool cs=b.mSeedBank.mNumPackets>10||!b.mSeedBank.mVisible||seeds.Any(x=>x.type<0);
            complete=!cp&&!cz&&!cc&&!cs;
            if(ai&&complete&&!Dragging(app)&&b.mCursorObject.mCursorType==CursorType.Normal&&!b.HasConveyorBeltSeedBank())
            {
                var table=PlantReject.Capture(app);
                foreach(var card in seeds)if(card.ready)
                    for(int r=1;r<=rows;r++)for(int c=1;c<=9;c++)if(AllowedPlant(b,table,card.slot,r,c,card.type))
                        Add(new(1+(card.slot-1)*54+(r-1)*9+c-1,"plant",slot:card.slot,row:r,col:c,type:card.type));
                if(b.mShowShovel)
                {
                    int extra=0;
                    foreach(var g in pv.Take(MaxPlants).GroupBy(x=>(x.mRow,x.mPlantCol)))
                        foreach(var plant in g.Where(x=>ShovelLayer(b,x)))
                        {
                            int id=g.Count()==1?541+plant.mRow*9+plant.mPlantCol:11000+extra++;
                            Add(new(id,"shovel",row:plant.mRow+1,col:plant.mPlantCol+1,type:(int)plant.mSeedType,plantId:plant.ControlId));
                        }
                }
                foreach(var cob in cobs.Where(c=>c.ready))
                    for(int aimRow=1;aimRow<=rows;aimRow++)
                        Add(new(12000+((cob.row-1)*9+cob.col-1)*6+aimRow-1,"fire-cob",row:cob.row,col:cob.col,plantId:cob.id,targetRow:aimRow));
                foreach(var c in coins)Add(new(595+c.slot,"collect",coinId:c.id,type:c.type));
            }
            if(app.CanPauseNow())Add(new(9100,"pause"));
            var mask=Enumerable.Range(0,723).Select(i=>legal.ContainsKey(i)?1:0).ToArray();
            p=new {frame=new {sun=b.mSunMoney,wave=b.mCurrentWave,rows,cols=9,complete,enemiesHidden=hidden,
                truncated=new {plants=cp,zombies=cz,seeds=cs,coins=cc,placeItems=false},plants,zombies,seeds},
                mowers,coins,specialDrops=special.Take(MaxCoins).Select(Special).ToArray(),cobs,cobAim=new {unit="hundredths-of-column",min=50,max=950,defaultCol100=DefaultAim},activeRows=b.mPlantRow.Select(r=>(int)r).ToArray(),mask};
        }
        else if(app.mGameScene==GameScenes.Award)phase="award";
        else if(app.mGameScene==GameScenes.ZombiesWon)phase="lost";
        else if(app.mGameScene==GameScenes.Loading)phase="loading";
        else if(!SafeMode(app))phase="unsupported-cheat-or-speed-mode";
        actions=legal;leaseId=++serial;leaseEpoch=epoch;leaseAppTick=app.mAppCounter;leaseStamp=Stopwatch.GetTimestamp();
        var top=app.mDialogList.Last?.Value;
        string readOnlyReason=!ai?"human-control":app.GetDialogCount()!=0 && phase is not ("new-profile" or "options" or "paused" or "lost")?"human-confirmation-required":
            legal.Count<=1?(phase=="loading"||phase=="menu-transition"||phase=="chooser"?"wait-for-native-ui":"unsupported-or-transition"):null;
        return new {ok=true,protocol="pvzlive1",readOnlyReason,dialog=top==null?null:new {id=top.mId,header=top.mDialogHeader},epoch,snapshot=leaseId,ageLimitMs=MaxAgeMs,ageLimitTicks=MaxAgeTicks,tick=b?.mMainCounter??-1,appTick=app.mAppCounter,scene=app.mGameScene.ToString(),phase,mode=app.mGameMode.ToString(),level=b?.mLevel,profileLevel=app.mPlayerInfo?.mLevel,owner=ai?"ai":"human",ownership,paused=b?.mPaused??false,modal=app.GetDialogCount()!=0,complete,p,deck,menu=menuView,legal=legal.Values.OrderBy(x=>x.id).ToArray()};
    }
    private string Apply(LawnApp app,ActionSpec a,string name,int aim)
    {
        var b=app.mBoard;
        switch(a.kind)
        {
            case "wait": return "no-op";
            case "menu-select": return InvokeMenu(app,a);
            case "title-continue":if(!Title(app))return "state-changed";app.mTitleScreen.MouseDown(0,0,1);return app.mTitleScreen==null?"title-continued":"title-not-continued";
            case "create-profile":if(!Profile(app))return "state-changed";((NewUserDialog)app.GetDialog(30)).SetName(name);app.ButtonDepress(2030);return app.mPlayerInfo!=null?"profile-created":"profile-not-created";
            case "start-adventure":return InvokeMenu(app,a);
            case "pause":if(!Active(app)||!app.CanPauseNow())return "state-changed";app.DoPauseDialog();return Paused(app)?"paused":"pause-unconfirmed";
            case "resume":if(!Paused(app))return "state-changed";app.KillDialog(19);return b!=null&&!b.mPaused?"resumed":"resume-unconfirmed";
            case "deck-pick":case "deck-remove":case "deck-start":
            {
                if(!Chooser(app))return "state-changed";
                string command=a.kind=="deck-pick"?$"deckpick {a.type}":a.kind=="deck-remove"?$"deckremove {a.slot}":"deckstart";
                // Remove must still refer to exactly the observed card in slot.
                if(a.kind=="deck-remove")
                {
                    var state=JsonSerializer.SerializeToElement(DeckControl.Request(app,"deckstate"));
                    if(!state.TryGetProperty("selected",out var arr)||!arr.EnumerateArray().Any(s=>s.GetProperty("slot").GetInt32()==a.slot&&s.GetProperty("seed").GetInt32()==a.type))return "deck-slot-changed";
                }
                var result=JsonSerializer.SerializeToElement(DeckControl.Request(app,command));
                return result.GetProperty("ok").GetBoolean()?result.GetProperty("result").GetString():result.GetProperty("error").GetString();
            }
            case "collect-award":
                if(!Award(app))return "state-changed";
                var award=b.mCoins.Find(c=>c.ControlId==a.coinId&&CoinVisible(b,c)&&c.IsLevelAward()&&(int)c.mType==a.type);
                if(award==null)return "award-expired";
                return CollectAward(app,b,award);
        }
        if(!Active(app)||b.HasConveyorBeltSeedBank()||b.mCursorObject?.mCursorType!=CursorType.Normal)return "state-changed-or-cursor-busy";
        switch(a.kind)
        {
            case "plant":
                if(!AllowedPlant(b,PlantReject.Capture(app),a.slot,a.row,a.col,a.type))return "plant-no-longer-legal";
                // Usable-seed drops may cease native hit-testing once a seed is held.
                if(GameBridge.LiveSpecialAtCell(b,a.row,a.col))return "special-drop-occluded";
                return GameBridge.Plant(app,new WaveControl.Card(100+a.slot,a.row,a.col));
            case "shovel":
                var plant=b.mPlants.Find(p=>p.ControlId==a.plantId&&PlantVisible(p,Rows(b))&&p.mRow+1==a.row&&p.mPlantCol+1==a.col&&(int)p.mSeedType==a.type);
                if(!b.mShowShovel||plant==null||!ShovelLayer(b,plant))return "shovel-target-changed";
                if(GameBridge.LiveSpecialAtCell(b,a.row,a.col))return "special-drop-occluded";
                return GameBridge.Shovel(app,new[]{a.row,a.col,a.type,a.plantId});
            case "fire-cob":return LiveFire(app,a,aim);
            case "collect":
                var coin=b.mCoins.Find(c=>c.ControlId==a.coinId&&CoinAllowed(b,c)&&(int)c.mType==a.type);
                return coin==null?"coin-expired":GameBridge.LiveCollect(app,coin);
            default:return "unsupported";
        }
    }
    private static string CollectAward(LawnApp app,Board b,Coin coin)
    {
        return GameBridge.LiveClickDrop(app,b,coin,true);
    }
}
#endif
