#if PVZ_MACHINE_CONTROL
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Linq;
using System.Threading;
using Sexy;

namespace Lawn.MachineControl;

internal sealed partial class GameBridge
{
    internal static GameBridge Instance { get; private set; }
    private readonly Protocol protocol = new();
    private readonly StdioChannel channel = new();
    // Mode is fixed by the local process entry, never by a remote request,
    // environment variable, desktop hook, or a private compatibility option.
    private bool backgroundMode,backgroundClaimed,backgroundEngaged,backgroundRevoked;
    private string backgroundRevocation;
    private object backgroundRevocationContext;
    internal bool BackgroundRunEnabled=>backgroundMode&&!backgroundRevoked;
    internal bool BackgroundClaimed=>BackgroundRunEnabled&&backgroundClaimed&&!channel.Ended;
    internal bool BackgroundEngaged=>BackgroundClaimed&&backgroundEngaged;
    internal bool BackgroundRevoked=>backgroundRevoked;
    internal static bool HasLocalCapture(LawnApp app)=>app?.mWidgetManager is {} w&&
        (w.mActualDownButtons!=0||w.mDownButtons!=0||w.mLastDownWidget!=null);
    private object BackgroundState()=>new {ok=true,profile="background-owned-v1",enabled=backgroundMode,
        claimed=BackgroundClaimed,engaged=BackgroundEngaged,revoked=backgroundRevoked,
        reason=backgroundRevocation,focused=!desktopUnfocused,revocation=backgroundRevocationContext};
    internal void ObserveBackgroundFocus(bool focused)
    {
        if(!backgroundMode||desktopUnfocused==!focused)return;
        desktopUnfocused=!focused;keyEdges.Clear();pendingPress.Clear();
    }
    internal static bool ControlRun { get; private set; }
    private WaveControl waves;
    private OrdinaryOps ordinary;
    private VisibleFrame visible;
    private DeckRoster deckRoster; // initialized only by explicit read-only preview request
    // Explicit legacy compatibility launch only. No arbitrary private mod,
    // debug state mutation, or protocol option can enable this capability.
    private PrivateRosterScenario legacyExactRoster;
    private LegacyRosterScope<Board> legacyScope;
    private const string LegacyExactRosterProfile="legacy-avz-exact-roster-v1";
    private ScriptHud hud; // explicit script-only render overlay
    private AutoCollect autoCollect; // lazily created by an explicit v2 config
    private Board inputBoard;
    private long boardSession; // opt-in v2 identity, independent of active/pause epochs
    private int inputTick=-1;
    private bool scriptedInput;
    // Explicit offline test lease. Never armed in normal game or by an
    // ordinary control session. Each held tick has a hard wall-clock cap.
    private bool syncArmed,syncRelease;
    private long syncEpoch=-1;
    private int syncTicks,syncRequests;
    private const int SyncTickLimit=120000,SyncRequestsPerTick=96;
    // Explicit read-only effect observer. No timers, plants, or board state
    // are mutated. The queue belongs to one native control epoch only.
    private readonly record struct NativePlantEffect(long seq,int id,int type,int row,int col,int tick);
    private readonly Queue<NativePlantEffect> plantEffects=new();
    private bool effectsEnabled,effectsFailed;
#if PVZ_AVZ_PRIVATE_COMPAT
    private bool originalFoglessEffects;
    private bool originalAshTimingEnabled;
    private long originalAshTimingEpoch=-1;
    private readonly record struct OriginalAshTarget(int Type,int Row,int Col,int Id,int Target,int Registered);
    private readonly Dictionary<int,OriginalAshTarget> originalAshTargets=new();
    private readonly HashSet<int> originalAshUsed=new();
    // Only a real ordinary successful click in this held game can create this proof.
    private readonly record struct FreshAshCard(int Type,int Row,int Col,int Id,int Tick,long Epoch);
    private readonly Dictionary<int,FreshAshCard> freshAshCards=new();
    private readonly DelayedAshScope delayedAsh=new();
    private bool MayObserveFreshAsh(LawnApp app)=>originalAshTimingEnabled&&originalAshTimingEpoch==protocol.Epoch&&
        originalFoglessEffects&&effectsEnabled&&!effectsFailed&&effectEpoch==protocol.Epoch&&OriginalFoglessEffectsAllowed(app);
    private void KeepFreshAsh(LawnApp app,FreshAshCard proof){
        if(!MayObserveFreshAsh(app)||proof.Tick!=app.mBoard.mMainCounter||proof.Epoch!=protocol.Epoch)return;
        foreach(var key in freshAshCards.Where(x=>x.Value.Tick<proof.Tick).Select(x=>x.Key).ToArray())freshAshCards.Remove(key);
        if(freshAshCards.Count<16)freshAshCards.TryAdd(proof.Id,proof);
        delayedAsh.Observe(new DelayedAshScope.Card(proof.Epoch,proof.Tick,proof.Type,proof.Row,proof.Col,proof.Id));
    }
    private void ClearOriginalAshTiming(){
        originalAshTimingEnabled=false;originalAshTimingEpoch=-1;originalAshTargets.Clear();originalAshUsed.Clear();freshAshCards.Clear();delayedAsh.Clear();
    }
    // Deliberately narrow AvZ241030 correction for the reviewed Temporal calls:
    // ordinary native Doom/Ice identities, 100cs after a fresh observed card,
    // exactly at target-10 held tick, and only the <=3cs original correction.
    // No generic countdown write, memory offset, or future mutation endpoint.
    private object OriginalAshTimingRequest(LawnApp app,string command,bool active,int tick){
        if(!privateAvzCompatibility||!privateScenarioAllowed)return Protocol.Error("original-ash-timing-disabled");
        if(command=="avz-debug-ash-timing-info")
            return new {ok=true,profile="private-original-ash-timing-v1",isolatedOnly=true,changesTimer=true,maxDelta=3};
        if(command=="avz-debug-ash-timing disable"){ClearOriginalAshTiming();return new {ok=true,enabled=false};}
        if(!active||!OriginalFoglessEffectsAllowed(app)||!effectsEnabled||effectsFailed||!originalFoglessEffects||
           effectEpoch!=protocol.Epoch){
            ClearOriginalAshTiming();return Protocol.Error("original-ash-timing-requires-held-original-effects");
        }
        if(command=="avz-debug-ash-timing enable"){
            if(originalAshTimingEnabled)return Protocol.Error("original-ash-timing-already-enabled");
            ClearOriginalAshTiming();originalAshTimingEnabled=true;originalAshTimingEpoch=protocol.Epoch;delayedAsh.Begin(protocol.Epoch);
            return new {ok=true,enabled=true,epoch=protocol.Epoch,tick};
        }
        if(!originalAshTimingEnabled||originalAshTimingEpoch!=protocol.Epoch)
            return Protocol.Error("original-ash-timing-not-enabled");
        var f=command.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        if(f.Length>=2&&f[1] is "register-delayed" or "inspect-delayed" or "apply-delayed")
            return OriginalDelayedAshRequest(app,f,tick);
        // Read only: complete live same-type projection at the held tick. The ordinal is
        // the native List index, NOT an emulated 1051 slot or a persistent identifier.
        if(f.Length==5&&f[1]=="inspect"){
            if(!long.TryParse(f[2],NumberStyles.None,CultureInfo.InvariantCulture,out long inspectEpoch)||
               !int.TryParse(f[3],NumberStyles.None,CultureInfo.InvariantCulture,out int inspectTick)||
               !int.TryParse(f[4],NumberStyles.None,CultureInfo.InvariantCulture,out int inspectType)||
               inspectType is not (14 or 15)||inspectEpoch!=protocol.Epoch||inspectTick!=tick||
               app.mBoard.mPlants.Count>VisibleFrame.ScanBudget)
                return Protocol.Error("original-ash-inspect-stale-or-malformed");
            var owners=app.mBoard.mPlants.Select((p,i)=>new {p,i})
                .Where(x=>x.p!=null&&!x.p.mDead&&!x.p.mSquished&&(int)x.p.mSeedType==inspectType)
                .Select(x=>new {ordinal=x.i,id=x.p.ControlId,row=x.p.mRow+1,col=x.p.mPlantCol+1,
                  state2=x.p.mState==PlantState.Doingspecial,countdown=x.p.mDoSpecialCountdown,
                  eligible=x.p.mPlantHealth>0&&!x.p.mIsAsleep&&x.p.mVisible&&
                     x.p.mOnBungeeState!=PlantOnBungeeState.RisingWithBungee}).ToArray();
            if(owners.Length>64)return Protocol.Error("original-ash-inspect-capacity");
            return new {ok=true,profile="private-original-ash-inspect-v2",epoch=inspectEpoch,tick,type=inspectType,owners};
        }
        if(f.Length!=9||!long.TryParse(f[2],NumberStyles.None,CultureInfo.InvariantCulture,out long epoch)||
           !int.TryParse(f[3],NumberStyles.None,CultureInfo.InvariantCulture,out int observed)||epoch!=protocol.Epoch||observed!=tick||
           !int.TryParse(f[4],NumberStyles.None,CultureInfo.InvariantCulture,out int type)||type is not (14 or 15)||
           !int.TryParse(f[5],NumberStyles.None,CultureInfo.InvariantCulture,out int row)||row<1||row>(app.mBoard.StageHas6Rows()?6:5)||
           !int.TryParse(f[6],NumberStyles.None,CultureInfo.InvariantCulture,out int col)||col<1||col>Constants.GRIDSIZEX||
           !int.TryParse(f[7],NumberStyles.None,CultureInfo.InvariantCulture,out int id)||id<0||
           !int.TryParse(f[8],NumberStyles.None,CultureInfo.InvariantCulture,out int target))
            return Protocol.Error("original-ash-timing-stale-or-malformed");
        var b=app.mBoard;
        if(b.mPlants.Count>VisibleFrame.ScanBudget)return Protocol.Error("original-ash-timing-capacity");
        var found=b.mPlants.Where(p=>p!=null&&!p.mDead&&!p.mSquished&&p.mVisible&&p.mPlantHealth>0&&
            p.mOnBungeeState!=PlantOnBungeeState.RisingWithBungee&&p.mRow==row-1&&p.mPlantCol==col-1&&
            (int)p.mSeedType==type).Take(2).ToArray();
        if(found.Length!=1||found[0].ControlId!=id||found[0].mState!=PlantState.Doingspecial||found[0].mIsAsleep)
            return Protocol.Error("original-ash-timing-identity-or-state");
        var plant=found[0];
        if(f[1] is "register" or "register-same"){
            bool same=f[1]=="register-same";
            if(same&&(!freshAshCards.TryGetValue(id,out var fresh)||fresh.Type!=type||fresh.Row!=row||fresh.Col!=col||
                fresh.Tick!=tick-1||fresh.Epoch!=epoch||target!=fresh.Tick+100))
                return Protocol.Error("original-ash-timing-fresh-card-proof-missing");
            if(originalAshTargets.Count>=16||originalAshUsed.Count>=4096||tick>int.MaxValue-100||
               target!=tick+(same?99:100)||plant.mDoSpecialCountdown is <95 or >100||delayedAsh.Reserved(id)||!originalAshUsed.Add(id))
                return Protocol.Error("original-ash-timing-register-refused");
            originalAshTargets.Add(id,new OriginalAshTarget(type,row,col,id,target,tick));
            freshAshCards.Remove(id);
            return new {ok=true,epoch,tick,type,row,col,id,target,status="registered",countdown=plant.mDoSpecialCountdown};
        }
        if(f[1]!="apply"||!originalAshTargets.TryGetValue(id,out var reg)||reg.Type!=type||reg.Row!=row||reg.Col!=col||reg.Target!=target||
           tick!=target-10)return Protocol.Error("original-ash-timing-wrong-registration-or-tick");
        originalAshTargets.Remove(id);
        int before=plant.mDoSpecialCountdown;
        if(before is <7 or >13)
            return new {ok=true,epoch,tick,type,row,col,id,target,status="outside-tolerance",before,after=before};
        plant.mDoSpecialCountdown=10;
        Console.WriteLine($"PVZ_ORIGINAL_ASH_TIMING id={id} type={type} row={row} col={col} tick={tick} target={target} countdown={before}->10 (isolated original)");
        return new {ok=true,epoch,tick,type,row,col,id,target,status="corrected",before,after=10};
    }
    // Separate exact-100cs late-call reservation, bound to actual ordinary-card
    // proof and a native slot-order replay, not an arbitrary timer setter.
    private object OriginalDelayedAshRequest(LawnApp app,string[] f,int tick)
    {
        bool applying=f[1]=="apply-delayed";
        if(f.Length!=(applying?12:9)||!long.TryParse(f[2],NumberStyles.None,CultureInfo.InvariantCulture,out long e)||
           !int.TryParse(f[3],NumberStyles.None,CultureInfo.InvariantCulture,out int at)||e!=protocol.Epoch||at!=tick||
           !int.TryParse(f[4],NumberStyles.None,CultureInfo.InvariantCulture,out int type)||type is not (14 or 15)||
           !int.TryParse(f[5],NumberStyles.None,CultureInfo.InvariantCulture,out int row)||row<1||row>(app.mBoard.StageHas6Rows()?6:5)||
           !int.TryParse(f[6],NumberStyles.None,CultureInfo.InvariantCulture,out int col)||col<1||col>9||
           !int.TryParse(f[7],NumberStyles.None,CultureInfo.InvariantCulture,out int id)||id<0||
           !int.TryParse(f[8],NumberStyles.None,CultureInfo.InvariantCulture,out int target)||
           !PrivateFoglessHeldRejectAllowed(app))
            return Protocol.Error("delayed-ash-stale-or-malformed");
        try{
            var plants=app.mBoard.ReadOriginalDelayedAshOrder(e,tick);
            var owners=plants.Select(p=>new DelayedAshScope.Owner(p.ControlId,(int)p.mSeedType,p.mRow+1,p.mPlantCol+1,
                p.mState==PlantState.Doingspecial,p.mPlantHealth>0&&!p.mIsAsleep&&p.mVisible&&
                p.mOnBungeeState!=PlantOnBungeeState.RisingWithBungee,p.mDoSpecialCountdown)).ToArray();
            if(f[1]=="register-delayed"){
                if(originalAshUsed.Contains(id))return Protocol.Error("delayed-ash-already-normal-reserved");
                int pt=delayedAsh.Register(e,tick,type,row,col,id,target,owners);
                return new {ok=true,epoch=e,tick,type,row,col,id,target,status="registered",proofTick=pt};
            }
            DelayedAshScope.Result result;
            if(!applying)result=delayedAsh.Inspect(e,tick,type,row,col,id,target,owners);
            else{
                if(!int.TryParse(f[9],NumberStyles.AllowLeadingSign,CultureInfo.InvariantCulture,out int selected)||
                   !int.TryParse(f[10],NumberStyles.AllowLeadingSign,CultureInfo.InvariantCulture,out int proofTick)||
                   !int.TryParse(f[11],NumberStyles.AllowLeadingSign,CultureInfo.InvariantCulture,out int before))
                    return Protocol.Error("delayed-ash-invalid-selection");
                result=delayedAsh.Apply(e,tick,type,row,col,id,target,owners,selected,proofTick,before,
                    chosen=>originalAshUsed.Contains(chosen),chosen=>{
                        return CorrectOriginalDelayedAshPlant(plants.Single(x=>x.ControlId==chosen),chosen,type);
                    });
                Console.WriteLine($"PVZ_ORIGINAL_DELAYED_ASH status={result.Status} source={id} selected={result.Id} tick={tick} target={target} before={result.Before} after={result.After}");
            }
            return new {ok=true,epoch=e,tick,type,row,col,id,target,status=result.Status,
                selectedId=result.Id,selectedRow=result.Row,selectedCol=result.Col,proofTick=result.ProofTick,before=result.Before,after=result.After};
        }catch(InvalidOperationException ex){return Protocol.Error("delayed-ash-refused:"+ex.Message);}
    }
    internal static int CorrectOriginalDelayedAshPlant(Plant p,int chosen,int type)
    {
        if(p==null||p.ControlId!=chosen||p.mDead||p.mSquished||p.mState!=PlantState.Doingspecial||(int)p.mSeedType!=type||
           p.mDoSpecialCountdown<7||p.mDoSpecialCountdown>13||p.mPlantHealth<=0||p.mIsAsleep||!p.mVisible||
           p.mOnBungeeState==PlantOnBungeeState.RisingWithBungee)
            throw new InvalidOperationException("delayed ash current object no longer eligible");
        p.mDoSpecialCountdown=10;return p.mDoSpecialCountdown;
    }
    private bool OriginalFoglessEffectsAllowed(LawnApp app)
    {
        var board=app?.mBoard;
        return board!=null&&privateAvzCompatibility&&privateScenarioAllowed&&
            PrivateScopedFlag(board,2)&&Active(app)&&syncArmed&&!syncRelease&&
            syncEpoch==protocol.Epoch&&ReferenceEquals(board,inputBoard)&&
            board.mMainCounter==inputTick&&app.IsSurvivalMode()&&!app.UsesLastStandRules();
    }
#endif
    private long effectEpoch=-1,effectSequence;
    internal static void ObservePlantEffect(Plant plant)
    {
        var bridge=Instance;
        if (bridge==null||!bridge.effectsEnabled||bridge.effectsFailed)return;
        try{bridge.RecordPlantEffect(plant);}
        catch(Exception){bridge.effectsFailed=true;bridge.effectsEnabled=false;}
    }
    private void RecordPlantEffect(Plant plant)
    {
        if(plant==null||!ReferenceEquals(plant.mBoard,inputBoard)||effectEpoch!=protocol.Epoch||
           plant.mApp==null||plant.mBoard==null||!plant.mVisible||plant.mSquished||plant.mPlantHealth<=0||
           plant.mOnBungeeState==PlantOnBungeeState.RisingWithBungee||
           plant.mSeedType is not (SeedType.Iceshroom or SeedType.Doomshroom or SeedType.Cherrybomb or SeedType.Jalapeno))return;
        var b=plant.mBoard;
        bool visible=OrdinaryGridVisibility.EntireCellVisible(OrdinaryGridVisibility.CaptureColumns(plant.mApp,b),plant.mRow,plant.mPlantCol,b.StageHas6Rows()?6:5);
#if PVZ_AVZ_PRIVATE_COMPAT
        if(originalFoglessEffects){
            // The effect is delivered during the actual advancing tick, not
            // while input is held. The explicitly leased board/epoch and
            // scenario authorization must still hold throughout that tick.
            if(!syncArmed||syncEpoch!=effectEpoch||!PrivateScopedFlag(b,2)){
                effectsEnabled=false;effectsFailed=true;plantEffects.Clear();return;
            }
            visible=true;
        }
#endif
        if(!visible)return;
        plantEffects.Enqueue(new NativePlantEffect(++effectSequence,plant.ControlId,(int)plant.mSeedType,plant.mRow+1,plant.mPlantCol+1,b.mMainCounter));
        if(plantEffects.Count>128)plantEffects.Dequeue();
    }
    private object PlantEffectRequest(LawnApp app,string s,bool active,int tick)
    {
        string[] f=s.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        if(f.Length==2&&f[1]=="disable"){
            effectsEnabled=false;effectsFailed=false;plantEffects.Clear();
#if PVZ_AVZ_PRIVATE_COMPAT
            originalFoglessEffects=false;ClearOriginalAshTiming();
#endif
            return new {ok=true,enabled=false};
        }
        if(!active||!syncArmed||syncRelease)return Protocol.Error("plant-effects-requires-held-sync");
#if PVZ_AVZ_PRIVATE_COMPAT
        if(f.Length==2&&f[1]=="enable-original"){
            if(effectsEnabled)return Protocol.Error("plant-effects-already-enabled");
            if(!OriginalFoglessEffectsAllowed(app))return Protocol.Error("original-fogless-effects-requires-authorized-held-scenario");
            originalFoglessEffects=true;effectsEnabled=true;effectsFailed=false;
            effectEpoch=protocol.Epoch;effectSequence=0;plantEffects.Clear();
            return new {ok=true,enabled=true,scope="original-fogless",epoch=effectEpoch,tick,next=effectSequence};
        }
#endif
        if(f.Length==2&&f[1]=="enable"){
            if(effectsEnabled)return Protocol.Error("plant-effects-already-enabled");
#if PVZ_AVZ_PRIVATE_COMPAT
            originalFoglessEffects=false;
#endif
            effectsEnabled=true;effectsFailed=false;effectEpoch=protocol.Epoch;effectSequence=0;plantEffects.Clear();
            return new {ok=true,enabled=true,epoch=effectEpoch,tick,next=effectSequence};
        }
        if(f.Length==4&&f[1]=="read"&&long.TryParse(f[2],NumberStyles.None,CultureInfo.InvariantCulture,out long epoch)&&
           long.TryParse(f[3],NumberStyles.None,CultureInfo.InvariantCulture,out long after)){
#if PVZ_AVZ_PRIVATE_COMPAT
            if(originalFoglessEffects&&!OriginalFoglessEffectsAllowed(app)){
                effectsEnabled=false;effectsFailed=true;plantEffects.Clear();originalFoglessEffects=false;
                return Protocol.Error("original-fogless-effect-authorization-lost");
            }
#endif
            if(!effectsEnabled||effectsFailed||epoch!=effectEpoch||epoch!=protocol.Epoch)return Protocol.Error("plant-effects-unavailable");
            if(after>effectSequence||(plantEffects.Count>0&&after<plantEffects.Peek().seq-1))return Protocol.Error("plant-effects-truncated");
            return new {ok=true,epoch=effectEpoch,tick,next=effectSequence,effects=plantEffects.Where(e=>e.seq>after).Select(e=>new {e.seq,e.id,e.type,e.row,e.col,e.tick}).ToArray()};
        }
        return Protocol.Error("invalid-plant-effects-command");
    }


    // Explicit visible-only cannon impact evidence, distinct from the
    // actual plant effects profile and from cannon action authorization.
    private readonly record struct NativeCobImpact(long seq,int id,int row,float x,int age,int tick);
    private readonly Queue<NativeCobImpact> cobImpacts=new();
    private bool cobImpactsEnabled,cobImpactsFailed;
    private long cobImpactEpoch=-1,cobImpactSequence;
    internal static void ObserveCobImpact(Projectile projectile)
    {
        var bridge=Instance;
        if(bridge==null||!bridge.cobImpactsEnabled||bridge.cobImpactsFailed)return;
        try{bridge.RecordCobImpact(projectile);}
        catch(Exception){bridge.cobImpactsFailed=true;bridge.cobImpactsEnabled=false;}
    }
    private void RecordCobImpact(Projectile p)
    {
        if(p==null||p.mApp==null||p.mBoard==null||!ReferenceEquals(p.mBoard,inputBoard)||
           cobImpactEpoch!=protocol.Epoch||p.mProjectileType!=ProjectileType.Cobbig||
           !float.IsFinite(p.mCobTargetX)||p.mCobTargetX<0||p.mCobTargetX>=800||p.mProjectileAge<0)return;
        var b=p.mBoard;int col=b.PixelToGridXKeepOnBoard((int)p.mCobTargetX,0);
        if(!OrdinaryGridVisibility.EntireCellVisible(OrdinaryGridVisibility.CaptureColumns(p.mApp,b),p.mCobTargetRow,col,b.StageHas6Rows()?6:5))return;
        // No collision target, damage count, or hidden enemy information.
        cobImpacts.Enqueue(new NativeCobImpact(++cobImpactSequence,p.ControlId,p.mCobTargetRow+1,p.mCobTargetX,p.mProjectileAge,b.mMainCounter));
        if(cobImpacts.Count>128)cobImpacts.Dequeue();
    }
    private object CobImpactRequest(string s,bool active,int tick)
    {
        string[] f=s.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        if(f.Length==2&&f[1]=="disable"){cobImpactsEnabled=false;cobImpactsFailed=false;cobImpacts.Clear();return new {ok=true,enabled=false};}
        if(!active||!syncArmed||syncRelease)return Protocol.Error("cob-impacts-requires-held-sync");
        if(f.Length==2&&f[1]=="enable"){
            if(cobImpactsEnabled)return Protocol.Error("cob-impacts-already-enabled");
            cobImpactsEnabled=true;cobImpactsFailed=false;cobImpactEpoch=protocol.Epoch;cobImpactSequence=0;cobImpacts.Clear();
            return new {ok=true,enabled=true,epoch=cobImpactEpoch,tick,next=cobImpactSequence};
        }
        if(f.Length==4&&f[1]=="read"&&long.TryParse(f[2],NumberStyles.None,CultureInfo.InvariantCulture,out long epoch)&&
           long.TryParse(f[3],NumberStyles.None,CultureInfo.InvariantCulture,out long after)){
            if(!cobImpactsEnabled||cobImpactsFailed||epoch!=cobImpactEpoch||epoch!=protocol.Epoch)return Protocol.Error("cob-impacts-unavailable");
            if(after>cobImpactSequence||(cobImpacts.Count>0&&after<cobImpacts.Peek().seq-1))return Protocol.Error("cob-impacts-truncated");
            return new {ok=true,epoch=cobImpactEpoch,tick,next=cobImpactSequence,impacts=cobImpacts.Where(e=>e.seq>after).Select(e=>new {e.seq,e.id,e.row,e.x,e.age,e.tick}).ToArray()};
        }
        return Protocol.Error("invalid-cob-impact-command");
    }
    // Game-focused registered action keys only. No text, menus, global
    // keyboard hook, unregistered keys, repeats, or ordinary input changes.
    private readonly HashSet<int> boardKeys=new();
    private readonly Queue<(long seq,int code,int tick,int? row,int? col100)> keyEdges=new();
    private bool keyMouse;
    // A typed edge becomes observable only on a held sync read, not on key-up.
    private readonly HashSet<int> heldKeys=new();
    private readonly Dictionary<int,(int tick,int? row,int? col100)> pendingPress=new();
    internal static void BoardFocusDeparted(Board board)
    {
        var bridge=Instance;
        if(bridge!=null&&ReferenceEquals(bridge.inputBoard,board))bridge.pendingPress.Clear();
    }
    private long keyEpoch=-1,keySequence;
    internal static void ObserveBoardKey(Board board,KeyCode key)
    {
        var bridge=Instance;
        if(bridge==null||bridge.desktopUnfocused||!bridge.syncArmed||bridge.boardKeys.Count==0)return;
        int code=(int)key;
        if(!bridge.boardKeys.Contains(code)||!ReferenceEquals(board,bridge.inputBoard)||
           bridge.keyEpoch!=bridge.protocol.Epoch||board.mApp==null||!Active(board.mApp)||
           board.mApp.GetDialogCount()!=0||!board.mApp.mWidgetManager.mHasFocus||
           !ReferenceEquals(board.mApp.mWidgetManager.mFocusWidget,board))return;
        // Bound overflow fails closed rather than retaining old keys.
        if(bridge.keyEdges.Count>=128){bridge.ClearBoardKeys();return;}
        int? row=null,col100=null;
        // Only capture position of explicitly registered board-focused action
        // key edges; never poll global cursor or unregistered key input.
        if(bridge.keyMouse)
        {
            var wm=board.mApp.mWidgetManager;
            int x=(int)((wm.mLastMouseX-board.mX)*Constants.IS),y=(int)((wm.mLastMouseY-board.mY)*Constants.IS);
            int columns=Constants.GRIDSIZEX,rows=board.StageHas6Rows()?6:5;
            int left=board.GridToPixelX(0,0),width=Constants.New.Board_GridCellSizeX;
            if(wm.mMouseIn&&wm.GetWidgetAt(wm.mLastMouseX,wm.mLastMouseY)==board&&x>=left&&x<left+columns*width)
            {
                int c=(x-left)/width,r=board.PixelToGridY(x,y);
                if(r>=0&&r<rows)
                {
                    int top=board.GridToPixelY(c,r),height=board.StageHasRoof()||board.StageHas6Rows()?Constants.New.Board_GridCellSizeY_6Rows:Constants.New.Board_GridCellSizeY_5Rows;
                    if(y>=top&&y<top+height){row=r+1;col100=50+(int)Math.Round(100.0*(x-left)/width);}
                }
            }
        }
        if(bridge.heldKeys.Contains(code)){
            bridge.pendingPress[code]=(board.mMainCounter,row,col100);
            return;
        }
        bridge.keyEdges.Enqueue((++bridge.keySequence,code,board.mMainCounter,row,col100));
    }
    private void ClearBoardKeys(){boardKeys.Clear();heldKeys.Clear();keyEdges.Clear();pendingPress.Clear();keyEpoch=-1;keyMouse=false;}
    private object BoardKeyRequest(string s,bool active,int tick)
    {
        string[] f=s.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        if(f.Length==2&&f[1]=="disable"){ClearBoardKeys();return new {ok=true,enabled=false};}
        if(!active||!syncArmed||syncRelease)return Protocol.Error("keys-require-held-sync");
        if(f.Length>=4&&f[1] is "enable" or "enable-mouse" or "enable-held" or "enable-held-mouse"){
            if(boardKeys.Count>0)return Protocol.Error("keys-already-enabled");
            bool heldMode=f[1] is "enable-held" or "enable-held-mouse";
            var typed=new HashSet<int>();
            var candidate=new HashSet<int>();
            if(!int.TryParse(f[2],out int count)||count<1||count>36||count!=f.Length-3)return Protocol.Error("invalid-key-count");
            foreach(string a in f.Skip(3)){
                bool held=heldMode&&a.StartsWith("H",StringComparison.Ordinal);
                if(!int.TryParse(held?a.Substring(1):a,NumberStyles.None,CultureInfo.InvariantCulture,out int code)||
                   !(code>=48&&code<=57||code>=65&&code<=90)||!candidate.Add(code))return Protocol.Error("invalid-key-code");
                if(held)typed.Add(code);
            }
            heldKeys.UnionWith(typed);boardKeys.UnionWith(candidate);keyEdges.Clear();pendingPress.Clear();keyEpoch=protocol.Epoch;keySequence=0;keyMouse=f[1] is "enable-mouse" or "enable-held-mouse";
            if(heldMode)return new {ok=true,enabled=true,epoch=keyEpoch,tick,next=keySequence,held=typed.OrderBy(x=>x).ToArray()};
            return new {ok=true,enabled=true,epoch=keyEpoch,tick,next=keySequence};
        }
        if(f.Length==4&&f[1]=="read"&&long.TryParse(f[2],out long epoch)&&long.TryParse(f[3],out long after)){
            if(boardKeys.Count==0||epoch!=keyEpoch||epoch!=protocol.Epoch)return Protocol.Error("keys-unavailable");
            if(after<0||after>keySequence||(keyEdges.Count>0&&after<keyEdges.Peek().seq-1))return Protocol.Error("keys-truncated");
            while(keyEdges.Count>0&&keyEdges.Peek().seq<=after)keyEdges.Dequeue();
            if(pendingPress.Count>0){
                var app=inputBoard?.mApp;
                if(!desktopUnfocused&&app!=null&&app.GetDialogCount()==0&&app.mWidgetManager.mHasFocus&&
                   ReferenceEquals(app.mWidgetManager.mFocusWidget,inputBoard)){
                    foreach(var pair in pendingPress){
                        if(!app.mWidgetManager.mKeyDown[pair.Key])continue;
                        if(keyEdges.Count>=128){ClearBoardKeys();return Protocol.Error("keys-truncated");}
                        var p=pair.Value;
                        keyEdges.Enqueue((++keySequence,pair.Key,p.tick,p.row,p.col100));
                    }
                }
                pendingPress.Clear();
            }
            return new {ok=true,epoch=keyEpoch,tick,next=keySequence,keys=keyEdges.Select(e=>new {e.seq,e.code,e.tick,e.row,e.col100}).ToArray()};
        }
        return Protocol.Error("invalid-key-command");
    }
    // One observed ordinary UI click at a time. Never call PreNewGame,
    // DoBackToMain, save deletion, dialog confirmation, or unlock methods.
    private static bool MenuClick(LawnApp app,Widget owner,int x,int y,Action refresh=null)
    {
        var wm=app.mWidgetManager;
        if((!wm.mHasFocus&&Instance?.BackgroundClaimed!=true)||wm.mActualDownButtons!=0||wm.mDownButtons!=0||wm.mLastDownWidget!=null||
           wm.GetWidgetAt(x,y)!=owner)return false;
        wm.MouseMove(x,y);refresh?.Invoke();
        if(wm.GetWidgetAt(x,y)!=owner)return false;
        wm.MouseDown(x,y,1);wm.MouseUp(x,y,1);return true;
    }
    private static bool MenuClick(LawnApp app,Widget target)
    {
        if(target==null||!target.mVisible||target.mDisabled||target.mWidth<=0||target.mHeight<=0)return false;
        var p=target.GetAbsPos();return MenuClick(app,target,(int)p.x+target.mWidth/2,(int)p.y+target.mHeight/2);
    }
    private object NativeMenuRequest(LawnApp app,string command)
    {
        if(command=="menu state")return new {ok=true,scene=app.mGameScene.ToString(),mode=(int)app.mGameMode,
            board=app.mBoard!=null,modal=app.GetDialogCount()!=0,leavePrompt=app.GetDialog(22)!=null,
            profile=app.mPlayerInfo!=null,main=app.mGameSelector?.ControlMainReady==true,
            survivalEntry=app.mGameSelector?.ControlSurvivalEntryReady==true,
            survivalPage=app.mChallengeScreen?.mPageIndex==ChallengePage.Survival};
        if(app.mPlayerInfo==null||app.mEasyPlantingCheat||app.mDebugKeysEnabled||app.mTodCheatKeys)return Protocol.Error("ordinary-menu-profile-unavailable");
        if(command=="menu leave-options")
        {
            var b=app.mBoard;
            if(!Active(app)||app.GetDialogCount()!=0||b==null||!b.NeedSaveGame()||app.BoardSaveChoicePending||b.mLevelComplete||b.mBoardFadeOutCounter>=0||b.mNextSurvivalStageCounter>0||
                b.mCursorObject.mCursorType!=CursorType.Normal||b.mMenuButton==null||b.mMenuButton.mDisabled||b.mMenuButton.mBtnNoDraw)
                return Protocol.Error("ordinary-leave-unavailable");
            var q=b.mMenuButton;var p=b.GetAbsPos();int x=(int)p.x+q.mX+q.mWidth/2,y=(int)p.y+q.mY+q.mHeight/2;
            if(!MenuClick(app,b,x,y,q.Update))return Protocol.Error("menu-input-occluded");
            if(app.GetDialog(2) is not NewOptionsDialog)return Protocol.Error("options-not-opened");
            return new {ok=true,result="options-opened"};
        }
        if(command=="menu leave-request")
        {
            // A no-save native exit could immediately destroy the board. Only
            // proceed where this button MUST produce the ordinary Leave dialog.
            if(app.mBoard==null||!app.mBoard.NeedSaveGame()||app.BoardSaveChoicePending||app.mBoard.mLevelComplete||app.mBoard.mBoardFadeOutCounter>=0||app.mBoard.mNextSurvivalStageCounter>0||app.GetDialogCount()!=1||
                app.GetDialog(2) is not NewOptionsDialog d)
                return Protocol.Error("ordinary-leave-confirmation-unavailable");
            if(!MenuClick(app,d.mBackToMainButton))return Protocol.Error("menu-input-occluded");
            if(app.GetDialog(22)==null)return Protocol.Error("leave-confirmation-not-opened");
            return new {ok=true,result="human-confirmation-required"};
        }
        if(app.GetDialogCount()!=0||app.mBoard!=null)return Protocol.Error("menu-user-decision-required");
        if(command=="menu adventure"&&app.mGameScene==GameScenes.Menu&&app.mGameSelector?.ControlMainReady==true)
            return MenuClick(app,app.mGameSelector.mAdventureButton)?new {ok=true,result="adventure-clicked"}:Protocol.Error("menu-input-occluded");
        if(command=="menu survival-open"&&app.mGameScene==GameScenes.Menu&&app.mGameSelector?.ControlMainReady==true)
            return MenuClick(app,app.mGameSelector.mMoreWaysToPlayButton)?new {ok=true,result="more-ways-clicked"}:Protocol.Error("menu-input-occluded");
        if(command=="menu survival-page"&&app.mGameScene==GameScenes.Menu&&app.mGameSelector?.ControlSurvivalEntryReady==true)
            return MenuClick(app,app.mGameSelector.mChallengePageSurvivalButton)?new {ok=true,result="survival-page-clicked"}:Protocol.Error("menu-input-occluded");
        string[] parts=command.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        if(parts.Length==3&&parts[1]=="survival-mode"&&int.TryParse(parts[2],out int mode)&&mode>=1&&mode<=15&&
            app.mGameScene==GameScenes.Challenge&&app.mChallengeScreen is {mPageIndex:ChallengePage.Survival,mUnlockState:UnlockingState.Off} screen)
        {
            int idx=Array.FindIndex(ChallengeScreen.gChallengeDefs,x=>(int)x.mChallengeMode==mode&&x.mPage==ChallengePage.Survival);
            if(idx<0||screen.MoreTrophiesNeeded(idx)!=0)return Protocol.Error("native-survival-locked");
            var button=screen.mChallengeButton[idx];var scroll=screen.mScrollWidget;
            if(button==null||!button.mVisible||button.mDisabled||scroll==null)return Protocol.Error("native-survival-unavailable");
            var center=button.GetAbsPos();var origin=scroll.GetAbsPos();int px=(int)center.x+button.mWidth/2,py=(int)center.y+button.mHeight/2;
            if(!scroll.ControlHitChild(button,px-(int)origin.x,py-(int)origin.y))return Protocol.Error("native-survival-button-occluded");
            return MenuClick(app,scroll,px,py)?new {ok=true,result="survival-mode-clicked"}:Protocol.Error("menu-input-occluded");
        }
        return Protocol.Error("ordinary-menu-state-unavailable");
    }
#if PVZ_AVZ_PRIVATE_COMPAT
    // Dedicated test-only launch, never enabled by ordinary StartV2(), CLI,
    // AI/training or a protocol request. Caller supplies a NEW disposable path.
    private bool privateAvzCompatibility;
    private string privateProfileRoot;
    private bool privateScenarioAllowed;
    private Board privateModsBoard;
    private readonly PrivateRosterScenario privateRosterScenario=new();
    private readonly VisibleFrame privateFogFrame=new(true);
    private readonly VisibleFrame strictFreshLegalityFrame=new(true);
    private long strictFreshEpoch=-1;private int strictFreshTick=-1,strictFreshReads;

    private int privateScopedMods;
    // The full upstream intents are advertised only after all constituent behavior
    // is proven; individual engine branches may be implemented before advertisement.
    // All constituent operations of the two contemporaneous upstream intents
    // have source mappings on this fixed board path. Runtime/battle equivalence
    // is not asserted; the independent admission runner remains offline-only.
    private const int AuthorPerformanceSupported = AuthorOptimizationScope.Improve|AuthorOptimizationScope.Accelerate;
    private readonly AuthorOptimizationScope authorOptimization = new(AuthorPerformanceSupported);
    private bool privateModsEverActive;
    internal static bool EnablePrivateScenarioForFixture()
    {
        if(Instance==null||!Instance.privateAvzCompatibility)return false;
        Instance.privateScenarioAllowed=true;
        Console.WriteLine("PVZ_PRIVATE_SCENARIO AUTHORIZED (isolated debug; incompatible with normal play tests)");
        return true;
    }
    private void ClearPrivateScopedMods()
    {
        if(privateScopedMods!=0)Console.WriteLine("PVZ_PRIVATE_SCOPED_MODS STOP");
        authorOptimization.Clear();privateScopedMods=0;privateModsBoard=null;privateModsEverActive=false;privateFogFrame.Clear();ClearOriginalAshTiming();
    }
    internal static bool PrivateAuthorPerformanceFlag(Board board,int flag)
    {
        var b=Instance;
        if(b==null||board==null||board.mChallenge==null||!b.privateAvzCompatibility||
           !b.privateScenarioAllowed||!b.syncArmed||b.backgroundRevoked||b.desktopUnfocused&&!b.BackgroundRunEnabled)
            return false;
        return b.authorOptimization.Has(board,b.protocol.Epoch,board.mChallenge.mSurvivalStage,flag,true,true);
    }
    internal static bool PrivateScopedFlag(Board board,int flag)
    {
        var b=Instance;
        return b!=null&&b.privateAvzCompatibility&&b.privateScenarioAllowed&&
            board!=null&&ReferenceEquals(board,b.privateModsBoard)&&(b.privateScopedMods&flag)!=0;
    }
    internal static bool PrivateFoglessHeldRejectAllowed(LawnApp app)
    {
        var b=Instance;
        var board=app?.mBoard;
        return b!=null&&board!=null&&PrivateScopedFlag(board,2)&&Active(app)&&
            b.syncArmed&&!b.syncRelease&&b.syncEpoch==b.protocol.Epoch&&
            ReferenceEquals(board,b.inputBoard)&&board.mMainCounter==b.inputTick&&
            app.IsSurvivalMode()&&!app.UsesLastStandRules();
    }
    // Original startup logging requires the actual native chooser balance,
    // without exposing it in ordinary roundstate or fabricating a live frame.
    private object PrivateStartupSunRead(LawnApp app,string command,bool active,int tick)
    {
        if(!privateAvzCompatibility||!privateScenarioAllowed)return Protocol.Error("private-startup-sun-disabled");
        var board=app.mBoard;
        if(active||board==null||board.mChallenge==null||!app.IsSurvivalMode()||app.UsesLastStandRules()||
           app.mGameScene!=GameScenes.LevelIntro||app.mSeedChooserScreen==null||!ReferenceEquals(app.mSeedChooserScreen.mBoard,board)||
           !ReferenceEquals(inputBoard,board)||inputTick!=tick||board.mMainCounter!=tick)
            return Protocol.Error("private-startup-sun-requires-chooser");
        var f=command.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        if(f.Length!=4||!long.TryParse(f[1],NumberStyles.None,CultureInfo.InvariantCulture,out long session)||session!=boardSession||
           !long.TryParse(f[2],NumberStyles.None,CultureInfo.InvariantCulture,out long epoch)||epoch!=protocol.Epoch||
           !int.TryParse(f[3],NumberStyles.None,CultureInfo.InvariantCulture,out int observed)||observed!=tick)
            return Protocol.Error("private-startup-sun-stale");
        if(board.mSunMoney<0)return Protocol.Error("private-startup-sun-unavailable");
        return new {ok=true,profile="private-avz-startup-sun-v1",boardSession,epoch,tick,round=board.mChallenge.mSurvivalStage,sun=board.mSunMoney};
    }
    internal static bool PrivateSavePathReadOnly(string path)
    {
        var b=Instance;
        if(b==null||!b.privateAvzCompatibility||!b.privateScenarioAllowed||
           (b.privateScopedMods&1)==0||b.privateProfileRoot==null)return false;
        string relative=System.IO.Path.GetRelativePath(b.privateProfileRoot,System.IO.Path.GetFullPath(path));
        return !System.IO.Path.IsPathRooted(relative)&&relative!=".."&&!relative.StartsWith(".."+System.IO.Path.DirectorySeparatorChar,StringComparison.Ordinal);
    }
    private bool privateWavelengthAllowed,privateTimingPoisoned;
    private Board privateTimedBoard;
    private int privateTimedWave,privateTimedLength,privateTimedAnchor,privateTimedRound,privateOldCountdown,privateOldStart,privateOldHp;
    private readonly VisibleFrame privateTimingFrame=new(false);
    internal static bool EnablePrivateWavelengthForFixture()
    {
        if(Instance==null||!Instance.privateAvzCompatibility||!Instance.privateScenarioAllowed)return false;
        Instance.privateWavelengthAllowed=true;
        Console.WriteLine("PVZ_PRIVATE_WAVELENGTH AUTHORIZED (isolated altered native timing)");
        return true;
    }
    private void FinishPrivateWavelength(Board board,int tick,bool active)
    {
        if(privateTimedBoard==null)return;
        if(ReferenceEquals(board,privateTimedBoard)&&board.mChallenge.mSurvivalStage==privateTimedRound&&board.mCurrentWave==privateTimedWave+1)
        {
            int elapsed=tick-privateTimedAnchor;
            if(elapsed!=privateTimedLength){privateTimingPoisoned=true;Console.WriteLine($"PVZ_PRIVATE_WAVELENGTH failed observed={elapsed} expected={privateTimedLength}");}
            else Console.WriteLine($"PVZ_PRIVATE_WAVELENGTH observed wave={privateTimedWave} elapsed={elapsed}");
            privateTimedBoard=null;privateTimingFrame.Clear();return;
        }
        if(!ReferenceEquals(board,privateTimedBoard)||!active||!syncArmed)AbortPrivateWavelength(tick);
    }
    private void AbortPrivateWavelength(int tick)
    {
        if(privateTimedBoard==null)return;
        // Best effort restore the old timer values only for the same wave.
        // Earlier HP-trigger evolution is no longer recoverable; reject any
        // further script work in this disposable profile, never normal play.
        if(privateTimedBoard.mCurrentWave==privateTimedWave)
        {
            privateTimedBoard.mZombieHealthToNextWave=privateOldHp;
            privateTimedBoard.mZombieCountDownStart=privateOldStart;
            privateTimedBoard.mZombieCountDown=Math.Max(1,privateOldCountdown-Math.Max(0,tick-privateTimedAnchor-1));
        }
        privateTimedBoard=null;privateTimingPoisoned=true;privateTimingFrame.Clear();
        Console.WriteLine("PVZ_PRIVATE_WAVELENGTH aborted; isolated scenario must restart");
    }
    private int? PrivateTimingLead(Board b)
    {
        if(!ReferenceEquals(b,privateTimedBoard)||b.mCurrentWave!=privateTimedWave||privateTimingPoisoned)return null;
        int remaining=b.mHugeWaveCountDown>0?b.mHugeWaveCountDown:b.mZombieCountDown+(b.IsFlagWave(b.mCurrentWave)?745:0);
        return remaining is >=0 and <=1800?remaining:null;
    }
    private object PrivateWavelengthRequest(LawnApp app,string command,bool active,int tick)
    {
        if(!privateAvzCompatibility||!privateScenarioAllowed||!privateWavelengthAllowed)return Protocol.Error("private-wavelength-disabled");
        if(command=="avz-debug-wavelength-info")return new {ok=true,profile="private-avz-wavelength-v1",altersWaveTiming=true,isolatedOnly=true};
        if(privateTimingPoisoned)return Protocol.Error("private-wavelength-scenario-invalidated");
        Board board=app.mBoard;var f=command.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        if(!active||!syncArmed||syncRelease||!app.IsSurvivalEndless(app.mGameMode)||app.UsesLastStandRules()||board==null||
           f.Length!=5||!long.TryParse(f[1],NumberStyles.None,CultureInfo.InvariantCulture,out long epoch)||
           !int.TryParse(f[2],NumberStyles.None,CultureInfo.InvariantCulture,out int observed)||
           !int.TryParse(f[3],NumberStyles.None,CultureInfo.InvariantCulture,out int wave)||
           !int.TryParse(f[4],NumberStyles.None,CultureInfo.InvariantCulture,out int length)||
           epoch!=protocol.Epoch||observed!=tick||wave!=board.mCurrentWave||wave<1||wave>=board.mNumWaves||
           waves.Anchor!=tick-1||privateTimedBoard!=null||board.mHugeWaveCountDown>0)
            return Protocol.Error("private-wavelength-requires-exact-wave-start-plus-one");
        bool flag=board.IsFlagWave(wave);
        if(length<(flag?1346:601)||length>(flag?5245:3100))return Protocol.Error("private-wavelength-out-of-range");
        int countdown=length-(flag?745:0);
        privateTimedBoard=board;privateTimedRound=board.mChallenge.mSurvivalStage;privateTimedWave=wave;privateTimedLength=length;privateTimedAnchor=tick-1;
        privateOldCountdown=board.mZombieCountDown;privateOldStart=board.mZombieCountDownStart;privateOldHp=board.mZombieHealthToNextWave;
        // Native equivalent of the documented original t+1 operation.
        // No direct wave advancement, old memory writes, or spawn interpolation.
        board.mZombieHealthToNextWave=-1;
        board.mZombieCountDown=countdown-1;board.mZombieCountDownStart=countdown;
        Console.WriteLine($"PVZ_PRIVATE_WAVELENGTH wave={wave} length={length} tick={tick} countdown={countdown-1}");
        return new {ok=true,epoch,tick,wave,length,countdown=board.mZombieCountDown,flag};
    }
    private int ActualAuthorPerformanceMask()
    {
        var current=NativeLocalePerformanceAdmission.InspectActualGameContent();
        return current.Allowed?AuthorPerformanceSupported:0; // Both original intents include the same locale requirement.
    }
    private object PrivateModsRequest(LawnApp app,string command,bool active,int tick)
    {
        if(!privateAvzCompatibility||!privateScenarioAllowed)return Protocol.Error("private-scenario-disabled");
        if(command=="avz-debug-mods-info")return new {ok=true,profile="private-avz-scoped-mods-v1",isolatedOnly=true,mods=new[]{"save-read-only","remove-fog-visual","disable-zombie-loot"},supportedPerformanceMask=ActualAuthorPerformanceMask(),performanceContract="author-scoped-performance-v1"};
        Board board=app.mBoard;
        bool intro=board!=null&&app.mGameScene==GameScenes.LevelIntro&&app.mSeedChooserScreen!=null;
        if(board==null||!app.IsSurvivalMode()||app.UsesLastStandRules()||
           (!syncArmed||syncRelease||(!intro&&!active)))return Protocol.Error("private-mods-requires-isolated-survival");
        var f=command.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        if(f.Length!=4||!long.TryParse(f[1],NumberStyles.None,CultureInfo.InvariantCulture,out long epoch)||
           !int.TryParse(f[2],NumberStyles.None,CultureInfo.InvariantCulture,out int observed)||
           !int.TryParse(f[3],NumberStyles.None,CultureInfo.InvariantCulture,out int mask)||mask<0||mask>31||epoch!=protocol.Epoch||observed!=tick)
           return Protocol.Error("private-mods-stale-or-invalid");
        int performance=mask&AuthorOptimizationScope.All;
        if(performance!=0&&((ActualAuthorPerformanceMask()&performance)!=performance||board.mChallenge==null||!authorOptimization.TrySet(board,epoch,board.mChallenge.mSurvivalStage,performance,intro,active,true,syncArmed&&!syncRelease)))
        {ClearPrivateScopedMods();return Protocol.Error("private-author-optimization-unavailable");}
        if(performance==0)authorOptimization.Clear();
        ClearPrivateTerminalRead();
        if(mask==0)ClearPrivateScopedMods();
        else {if(privateScopedMods!=mask||!ReferenceEquals(privateModsBoard,board))privateFogFrame.Clear();privateModsBoard=board;privateScopedMods=mask;privateModsEverActive=active;Console.WriteLine($"PVZ_PRIVATE_SCOPED_MODS mask={mask} tick={tick} (isolated debug)");}
        if(performance!=0)return new {ok=true,epoch,tick,mask=privateScopedMods,activePerformanceMask=authorOptimization.Enabled,performanceEvidence="offline-source-mapped"};
        return new {ok=true,epoch,tick,mask=privateScopedMods};
    }
    // Optional original lawn lattice: only actual static cell geometry, not
    // objects, crater/ice status, or a grant to play into hidden cells.
    private object PrivateGridRead(LawnApp app,string command,bool active,int tick)
    {
        if(!privateAvzCompatibility)return Protocol.Error("private-avz-disabled");
        if(command=="avz-debug-grid-info")return new {ok=true,profile="private-avz-grid-v1",readOnly=true,staticGeometryOnly=true};
        if(!active||!syncArmed||syncRelease||!app.IsSurvivalMode()||app.UsesLastStandRules())return Protocol.Error("private-grid-requires-held-survival");
        var f=command.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        if(f.Length!=3||f[0]!="avz-debug-grid"||!long.TryParse(f[1],NumberStyles.None,CultureInfo.InvariantCulture,out long epoch)||
            !int.TryParse(f[2],NumberStyles.None,CultureInfo.InvariantCulture,out int observed)||epoch!=protocol.Epoch||observed!=tick)
            return Protocol.Error("private-grid-stale-or-malformed");
        Board b=app.mBoard;
        if(b==null)return Protocol.Error("private-grid-unavailable");
        int rows=b.StageHas6Rows()?6:5;
        var centers=new List<object>(rows*Constants.GRIDSIZEX);
        for(int row=0;row<rows;row++)for(int col=0;col<Constants.GRIDSIZEX;col++)
        {
            int x=b.GridToPixelX(col,row)+40,y=b.GridToPixelY(col,row)+40;
            if(x is <-4096 or >4096||y is <-4096 or >4096)return Protocol.Error("private-grid-coordinate-range");
            centers.Add(new {row=row+1,col=col+1,x,y});
        }
        return new {ok=true,profile="private-avz-grid-v1",epoch,tick,rows,centers};
    }
    // Independent explicit private compatibility read: only actual current
    // ordinary-visible layers in a held native cell, after prior normal input.
    // No cached frame, no game-state write, no direct removal capability.
    private object PrivateHeldRemovalRead(LawnApp app,string command,bool active,int tick)
    {
        if(!privateAvzCompatibility)return Protocol.Error("held-removal-disabled");
        if(command=="avz-debug-removal-info")return new {ok=true,profile="private-held-removal-visible-v1",readOnly=true};
        var b=app.mBoard;
        if(!active||!syncArmed||syncRelease||!Active(app)||!app.IsSurvivalMode()||app.UsesLastStandRules()||
           !ReferenceEquals(inputBoard,b)||b.mMainCounter!=tick||app.GetDialogCount()!=0||
           b.mCursorObject.mCursorType!=CursorType.Normal||app.mWidgetManager.mActualDownButtons!=0||
           app.mWidgetManager.mDownButtons!=0||app.mWidgetManager.mLastDownWidget!=null)
            return Protocol.Error("held-removal-inactive");
        var f=command.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        if(f.Length<7||!long.TryParse(f[1],NumberStyles.None,CultureInfo.InvariantCulture,out long epoch)||
           !int.TryParse(f[2],NumberStyles.None,CultureInfo.InvariantCulture,out int observed)||epoch!=protocol.Epoch||observed!=tick)
            return Protocol.Error("held-removal-stale");
        int rows=b.StageHas6Rows()?6:5;
        if(!int.TryParse(f[3],out int row)||row<1||row>rows||!int.TryParse(f[4],out int col)||col<1||col>Constants.GRIDSIZEX||
           !int.TryParse(f[5],out int count)||count<1||count>32||f.Length!=6+count)
            return Protocol.Error("held-removal-invalid");
        var priorities=new int[count];
        for(int i=0;i<count;i++)if(!int.TryParse(f[6+i],NumberStyles.AllowLeadingSign,CultureInfo.InvariantCulture,out priorities[i])||
             priorities[i]<-1||priorities[i]>47)return Protocol.Error("held-removal-invalid");
        if(!OrdinaryGridVisibility.EntireCellVisible(OrdinaryGridVisibility.CaptureColumns(app,b),row-1,col-1,rows))
            return Protocol.Error("held-removal-hidden");
        if(b.mPlants.Count>VisibleFrame.ScanBudget)return Protocol.Error("held-removal-capacity");
        // A hidden live layer is not evidence of absence: reject rather than
        // choose a different visible layer behind it.
        var live=b.mPlants.Where(p=>p!=null&&!p.mDead&&!p.mSquished&&p.mPlantHealth>0&&p.mRow==row-1&&p.mPlantCol==col-1).ToArray();
        if(live.Any(p=>!VisibleFrame.VisiblePlant(p,rows)))return Protocol.Error("held-removal-hidden");
        foreach(int priority in priorities)
        {
            var choices=live.Where(p=>(int)p.mSeedType==priority||priority==-1&&p.mSeedType is not
                (SeedType.Pumpkinshell or SeedType.Flowerpot or SeedType.Lilypad or SeedType.InstantCoffee)).Take(2).ToArray();
            if(choices.Length>1)return Protocol.Error("held-removal-ambiguous");
            if(choices.Length==1)return new {ok=true,profile="private-held-removal-visible-v1",epoch,tick,row,col,
                status="target",type=(int)choices[0].mSeedType,id=choices[0].ControlId};
        }
        return new {ok=true,profile="private-held-removal-visible-v1",epoch,tick,row,col,status="empty",type=-1,id=-1};
    }
    // Explicit original local rectangle/eating fields. A second read-only
    // endpoint avoids widening PZD or ordinary visible frame telemetry.
    private object PrivateZombieExtrasRead(LawnApp app,string command,bool active,int tick)
    {
        if(!privateAvzCompatibility)return Protocol.Error("private-avz-disabled");
        if(command=="avz-debug-zombieextras-info")return new {ok=true,profile="private-avz-zombie-extras-v1",readOnly=true};
        if(!active||!syncArmed||syncRelease||!app.IsSurvivalMode()||app.UsesLastStandRules())return Protocol.Error("private-zombieextras-requires-held-survival");
        var f=command.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        if(f.Length!=3||f[0]!="avz-debug-zombieextras"||!long.TryParse(f[1],NumberStyles.None,CultureInfo.InvariantCulture,out long epoch)||
            !int.TryParse(f[2],NumberStyles.None,CultureInfo.InvariantCulture,out int observed)||epoch!=protocol.Epoch||observed!=tick)
            return Protocol.Error("private-zombieextras-stale-or-malformed");
        Board b=app.mBoard;
        if(b==null)return Protocol.Error("private-zombieextras-unavailable");
        static int? Offset(int v)=>v>=-4096&&v<=4096?v:null;
        static int? Height(int v)=>v>=0&&v<=4096?v:null;
        var zombies=b.mZombies.Where(z=>!z.mDead&&!z.IsDeadOrDying()&&z.mBodyHealth>0&&z.mFromWave>=0)
            .Select(z=>new {id=z.ControlId,hurtHeight=Height(z.mZombieRect.mHeight),bulletOrdinate=Offset(z.mZombieRect.mY),
                attackOrdinate=Offset(z.mZombieAttackRect.mY),isEat=z.mIsEating}).ToArray();
        if(zombies.Length>16384)return Protocol.Error("private-zombieextras-capacity");
        return new {ok=true,profile="private-avz-zombie-extras-v1",epoch,tick,zombies};
    }
    // Explicit read-only owner plant details. Keep the ordinary projection
    // and all native action eligibility independent of this compatibility read.
    private object PrivatePlantDetailsRead(LawnApp app,string command,bool active,int tick)
    {
        if(!privateAvzCompatibility)return Protocol.Error("private-avz-disabled");
        if(command=="avz-debug-plantdetails-info")return new {ok=true,profile="private-avz-plant-details-v1",readOnly=true};
        if(!active||!syncArmed||syncRelease||!app.IsSurvivalMode()||app.UsesLastStandRules())return Protocol.Error("private-plantdetails-requires-held-survival");
        var args=command.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        if(args.Length!=3||args[0]!="avz-debug-plantdetails"||!long.TryParse(args[1],NumberStyles.None,CultureInfo.InvariantCulture,out long epoch)||
            !int.TryParse(args[2],NumberStyles.None,CultureInfo.InvariantCulture,out int observed)||epoch!=protocol.Epoch||observed!=tick)
            return Protocol.Error("private-plantdetails-stale-or-malformed");
        Board b=app.mBoard;
        if(b==null)return Protocol.Error("private-plantdetails-unavailable");
        // The same positive-HP alive native list as the existing private
        // entities endpoint. The retail iterator also accepts any nondead,
        // nonsquished slot, so zero-HP transitional native rows differ.
        var plants=b.mPlants.Where(p=>!p.mDead&&!p.mSquished&&p.mPlantHealth>0).Select(p=>
        {
            int? state=p.mSeedType==SeedType.Cobcannon?p.mState switch
            {
                PlantState.CobcannonArming=>35,PlantState.CobcannonLoading=>36,
                PlantState.CobcannonReady=>37,PlantState.CobcannonFiring=>38,_=>null
            }:null;
            // GetPlantRect is pure: no cache write, state transition, or RNG.
            var rect=p.GetPlantRect();
            bool validPosition=p.mX is >=-4096 and <=4096&&p.mY is >=-4096 and <=4096;
            bool validDefense=rect.mX is >=-4096 and <=4096&&rect.mY is >=-4096 and <=4096&&rect.mWidth is >=0 and <=4096&&rect.mHeight is >=0 and <=4096;
            return new {id=p.ControlId,type=(int)p.mSeedType,row=p.mRow,col=p.mPlantCol,hp=p.mPlantHealth,
                asleep=p.mIsAsleep,maxHp=p.mPlantMaxHealth>0?(int?)p.mPlantMaxHealth:null,
                position=validPosition?new {x=p.mX,y=p.mY}:null,
                defense=validDefense?new {left=rect.mX,top=rect.mY,width=rect.mWidth,height=rect.mHeight}:null,
                state,stateCountdown=state.HasValue&&p.mStateCountdown>=0?(int?)p.mStateCountdown:null};
        }).ToArray();
        if(plants.Length>16384)return Protocol.Error("private-plantdetails-capacity");
        return new {ok=true,profile="private-avz-plant-details-v1",epoch,tick,plants};
    }
    private object PrivateEntityRead(LawnApp app,string command,bool active,int tick)
    {
        if(!privateAvzCompatibility)return Protocol.Error("private-avz-disabled");
        if(command=="avz-debug-entity-info")return new {ok=true,profile="private-avz-entities-v1",readOnly=true};
        if(!active||!syncArmed||syncRelease||!app.IsSurvivalMode()||app.UsesLastStandRules())return Protocol.Error("private-entity-requires-held-survival");
        var f=command.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        if(f.Length<3||!long.TryParse(f[1],NumberStyles.None,CultureInfo.InvariantCulture,out long epoch)||
           !int.TryParse(f[2],NumberStyles.None,CultureInfo.InvariantCulture,out int observed)||epoch!=protocol.Epoch||observed!=tick)
            return Protocol.Error("private-entity-stale");
        Board b=app.mBoard;
        if(f[0]=="avz-debug-entities"&&f.Length==3)
        {
            var plants=b.mPlants.Where(p=>!p.mDead&&!p.mSquished&&p.mPlantHealth>0).Select(p=>new {id=p.ControlId,type=(int)p.mSeedType,row=p.mRow,col=p.mPlantCol,hp=p.mPlantHealth,recentlyEaten=p.mRecentlyEatenCountdown}).ToArray();
            var zombies=b.mZombies.Where(z=>!z.mDead&&!z.IsDeadOrDying()&&z.mBodyHealth>0&&z.mFromWave>=0)
                .Select(z=>new {id=z.ControlId,type=(int)z.mZombieType,row=z.mRow,x=z.mPosX,hp=z.mBodyHealth,maxHp=z.mBodyMaxHealth,age=z.mZombieAge,speed=z.mVelX,fromWave=z.mFromWave,oneHp=z.mHelmHealth,twoHp=z.mShieldHealth,detail=VisibleFrame.ObservePrivateZombieDetail(z)}).ToArray();
            if(plants.Length>16384||zombies.Length>16384)return Protocol.Error("private-entity-capacity");
            return new {ok=true,profile="private-avz-entities-v1",epoch,tick,plants,zombies};
        }
        if(f[0]=="avz-debug-estimate"&&f.Length==5&&int.TryParse(f[3],NumberStyles.None,CultureInfo.InvariantCulture,out int id)&&
            int.TryParse(f[4],NumberStyles.None,CultureInfo.InvariantCulture,out int horizon)&&horizon>=1&&horizon<=820)
        {
            var zombie=b.mZombies.FirstOrDefault(z=>z.ControlId==id&&!z.mDead&&!z.IsDeadOrDying()&&z.mBodyHealth>0&&z.mFromWave>=0);
            if(zombie==null)return Protocol.Error("private-motion-id-unavailable");
            if(!zombie.TryEstimateNativeGroundMotion(horizon,out float[] path))return Protocol.Error("private-motion-unsupported-state");
            return new {ok=true,profile="private-avz-motion-assumption-v1",epoch,tick,id,path,
                assumption="unobstructed-unchilled-stable-ground-animation"};
        }
        return Protocol.Error("invalid-private-entity-command");
    }
    // Separate explicit capability: unlike wave observation, this changes
    // the native dance clock. Isolated fixture only; never ordinary or AI.
    private bool privateMaidAllowed;
    private int privateMaidMode;
    private long privateMaidEpoch=-1;
    internal static bool EnablePrivateMaidForFixture()
    {
        if(Instance==null||!Instance.privateAvzCompatibility)return false;
        Instance.privateMaidAllowed=true;
        Console.WriteLine("PVZ_PRIVATE_MAID AUTHORIZED (isolated test; alters dancer behavior)");
        return true;
    }
    private void ClearPrivateMaid()
    {
        if(privateMaidMode!=0)Console.WriteLine("PVZ_PRIVATE_MAID STOP (native dance clock restored)");
        privateMaidMode=0;privateMaidEpoch=-1;
    }
    internal static int PrivateDancerClock(Zombie zombie,int actual)
    {
        var b=Instance;
        if(b==null||!b.privateAvzCompatibility||!b.privateMaidAllowed||
           b.privateMaidMode==0||b.privateMaidEpoch!=b.protocol.Epoch||
           zombie==null||!ReferenceEquals(zombie.mBoard,b.inputBoard)||
           zombie.mZombieType is not (ZombieType.Dancer or ZombieType.BackupDancer))
            return actual;
        // Original published mode description and immediate counter constants:
        // 240 calls, 320 dances, 233 moves. Preserve the NEXT native modulo
        // and its UI/immobilization checks rather than patch machine code.
        return b.privateMaidMode switch {1=>240,2=>320,3=>233,_=>actual};
    }
    private object PrivateMaidRequest(LawnApp app,string command,bool active,int tick)
    {
        if(!privateAvzCompatibility||!privateMaidAllowed)return Protocol.Error("private-maid-disabled");
        if(command=="avz-debug-maid-info")return new {ok=true,profile="private-avz-maid-v1",altersDanceBehavior=true};
        var f=command.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        if(!active||!syncArmed||syncRelease||!app.IsSurvivalMode()||app.UsesLastStandRules()||
           f.Length!=4||!long.TryParse(f[1],NumberStyles.None,CultureInfo.InvariantCulture,out long epoch)||
           !int.TryParse(f[2],NumberStyles.None,CultureInfo.InvariantCulture,out int observed)||
           !int.TryParse(f[3],NumberStyles.None,CultureInfo.InvariantCulture,out int mode)||
           epoch!=protocol.Epoch||observed!=tick||mode<0||mode>3)
            return Protocol.Error("private-maid-requires-held-survival");
        if(mode==0)ClearPrivateMaid();
        else {privateMaidMode=mode;privateMaidEpoch=epoch;Console.WriteLine($"PVZ_PRIVATE_MAID ENABLE mode={mode} tick={tick} (isolated test)");}
        return new {ok=true,epoch,tick,mode=privateMaidMode};
    }
    private long privateFreezeUntil,privateFreezeHardUntil;
    private Board privateFreezeBoard;
    private object privateFreezeEffect;
    private string privateFreezeSha;
#if PVZ_REPLAY_QA
    private RandomNumbers.QaCheckpoint privateFreezeRng;
#endif
    private bool PrivateFrozen=>privateFreezeBoard!=null;
    private void ClearPrivateFreeze()
    {
        privateFreezeUntil=privateFreezeHardUntil=0;privateFreezeBoard=null;privateFreezeEffect=null;privateFreezeSha=null;
#if PVZ_REPLAY_QA
        privateFreezeRng=null;
#endif
    }
    private static string PrivateBoardHash(Board board)
    {
        var writer=Sexy.Buffer.CreateBoardWriter();
        if(!board.SaveToFile(writer))throw new InvalidOperationException("private freeze board save refused");
        var bytes=writer.GetWrittenBytes();
        if(bytes.Length<16||bytes.Length>2*1024*1024)throw new InvalidOperationException("private freeze board save size");
        return Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(bytes));
    }
    private bool PrivateFreezeLease(long now)=>PrivateFrozen&&now<privateFreezeUntil&&now<privateFreezeHardUntil;
    private object PrivateFreezeRequest(LawnApp app,string command,bool active,int tick,ref long syncDeadline)
    {
        if(!privateAvzCompatibility)return Protocol.Error("private-avz-disabled");
        if(!active||!syncArmed||syncRelease||!app.IsSurvivalMode()||app.UsesLastStandRules())return Protocol.Error("private-freeze-requires-held-survival");
        var f=command.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        if(f.Length!=3||!long.TryParse(f[1],NumberStyles.None,CultureInfo.InvariantCulture,out long epoch)||
           !int.TryParse(f[2],NumberStyles.None,CultureInfo.InvariantCulture,out int observed)||epoch!=protocol.Epoch||observed!=tick)
            return Protocol.Error("private-freeze-stale");
        long now=Stopwatch.GetTimestamp();
        if(f[0]=="avz-debug-freeze")
        {
            if(PrivateFrozen)return Protocol.Error("private-freeze-already-active");
            privateFreezeSha=PrivateBoardHash(app.mBoard);privateFreezeEffect=app.mEffectSystem;privateFreezeBoard=app.mBoard;
#if PVZ_REPLAY_QA
            privateFreezeRng=RandomNumbers.QaCapture();
#endif
            privateFreezeHardUntil=now+45*Stopwatch.Frequency;
            privateFreezeUntil=Math.Min(privateFreezeHardUntil,now+5*Stopwatch.Frequency);
            return new {ok=true,epoch,tick,frozen=true,sha256=privateFreezeSha,leaseMs=5000,hardMs=45000};
        }
        if(!PrivateFreezeLease(now))return Protocol.Error("private-freeze-expired");
        if(f[0]=="avz-debug-heartbeat")
        {
            privateFreezeUntil=Math.Min(privateFreezeHardUntil,now+5*Stopwatch.Frequency);
            return new {ok=true,epoch,tick,frozen=true};
        }
        if(f[0]=="avz-debug-resume")
        {
            bool sameBoard=ReferenceEquals(privateFreezeBoard,app.mBoard),sameEffect=ReferenceEquals(privateFreezeEffect,app.mEffectSystem);
            string sha=PrivateBoardHash(app.mBoard);bool sameBytes=sha==privateFreezeSha;
            bool? sameRng=null;
#if PVZ_REPLAY_QA
            var rng=RandomNumbers.QaCapture();
            sameRng=rng.Seed==privateFreezeRng.Seed&&rng.Reseeds==privateFreezeRng.Reseeds&&rng.Calls==privateFreezeRng.Calls&&ReferenceEquals(rng.Tail,privateFreezeRng.Tail);
#endif
            ClearPrivateFreeze();syncDeadline=Stopwatch.GetTimestamp()+2*Stopwatch.Frequency;
            if(!sameBoard||!sameEffect||!sameBytes||sameRng==false)
            {
                syncRelease=true;return Protocol.Error("private-freeze-live-changed");
            }
            return new {ok=true,epoch,tick,frozen=false,sameBoard,sameEffect,sameBytes,sameRng,sha256=sha};
        }
        return Protocol.Error("invalid-private-freeze-command");
    }
    internal static bool StartPrivateAvzV2(string freshProfile)
    {
        if(string.IsNullOrWhiteSpace(freshProfile)||!System.IO.Path.IsPathFullyQualified(freshProfile)||
           System.IO.Directory.Exists(freshProfile)||System.IO.File.Exists(freshProfile)||Instance!=null)return false;
        if(!Open(true))return false;
        Instance.privateAvzCompatibility=true;
        Instance.privateProfileRoot=System.IO.Path.GetFullPath(freshProfile);
        return true;
    }
    private object PrivateAvzRead(LawnApp app,string command,bool active,int tick)
    {
        if(!privateAvzCompatibility)return Protocol.Error("private-avz-disabled");
        if(command=="avz-debug-info")return new {ok=true,profile="private-avz-local-v1",readOnly=true};
        if(!active||!syncArmed||syncRelease||!app.IsSurvivalMode()||app.UsesLastStandRules())
            return Protocol.Error("private-avz-requires-held-survival");
        var f=command.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        if(f.Length!=3||f[0] is not ("avz-debug-read" or "avz-debug-capture")||!long.TryParse(f[1],NumberStyles.None,CultureInfo.InvariantCulture,out long epoch)||
           !int.TryParse(f[2],NumberStyles.None,CultureInfo.InvariantCulture,out int observed)||epoch!=protocol.Epoch||observed!=tick)
            return Protocol.Error("private-avz-stale-observation");
        Board b=app.mBoard;
        if(f[0]=="avz-debug-capture")
        {
            var writer=Sexy.Buffer.CreateBoardWriter();
            if(!b.SaveToFile(writer))return Protocol.Error("private-history-native-save-failed");
            byte[] bytes=writer.GetWrittenBytes();
            if(bytes.Length<16||bytes.Length>2*1024*1024||b.mMainCounter!=tick)
                return Protocol.Error("private-history-native-size-or-tick");
            return new {ok=true,profile="private-avz-history-v1",epoch,tick,
                sha256=Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(bytes)),
                size=bytes.Length,data=Convert.ToBase64String(bytes),sun=b.mSunMoney,wave=b.mCurrentWave,
                sunflower=b.mPlants.Any(p=>!p.mDead&&p.mRow==0&&p.mPlantCol==0&&p.mSeedType==SeedType.Sunflower)};
        }
        int n=b.mNumWaves;
        if(n<1||n>100||b.mCurrentWave<0||b.mCurrentWave>n||b.mZombiesInWave.GetLength(0)<n||b.mZombiesInWave.GetLength(1)!=50)
            return Protocol.Error("private-avz-unsupported-wave-layout");
        // Logical native spawn plan: after first Invalid, engine ignores slots.
        // Normalize only ignored slots, no type, count, RNG or gameplay writes.
        var rows=new int[n][];
        for(int i=0;i<n;i++)
        {
            rows[i]=new int[50];
            bool end=false;
            for(int j=0;j<50;j++)
            {
                int type=(int)b.mZombiesInWave[i,j];
                if(type==-1)end=true;
                if(!end&&(type<0||type>32))return Protocol.Error("private-avz-unsupported-zombie-type");
                rows[i][j]=end?-1:type;
            }
        }
        return new {ok=true,profile="private-avz-local-v1",epoch,tick,wave=b.mCurrentWave,
            refreshCountdown=b.mZombieCountDown,rows};
    }
#endif
    private Action markAttempt; // cache once per v2 session, not once per tick
    private void MarkScriptInput() => scriptedInput=true;
    internal static bool Start() => Open(false);
    internal static bool StartV2() => Open(true);
    internal static bool StartBackgroundV2() => Open(true,true);
    internal static bool StartLegacyExactRosterBackgroundV2() => Open(true,true,true);
    private static bool Open(bool v2,bool background=false,bool legacyRoster=false)
    {
        if (!Console.IsInputRedirected || !Console.IsOutputRedirected||Instance!=null||background&&!v2) return false;
        var bridge = new GameBridge{backgroundMode=background};
        // Cannot be reached from any ordinary CLI/AI training startup.
        if(legacyRoster){if(!background||!v2)return false;bridge.legacyExactRoster=new PrivateRosterScenario();bridge.legacyScope=new();}
        if (v2) {bridge.waves = new WaveControl(); bridge.ordinary=new OrdinaryOps(); bridge.visible=new VisibleFrame();bridge.markAttempt=bridge.MarkScriptInput;}
        Instance = bridge;
        ControlRun = true;
        new Thread(() => bridge.channel.Run(Console.In, Console.Out, v2 ? "PVZCTL2 " : StdioChannel.Prefix))
            { IsBackground = true, Name = "PvZ control stdio" }.Start();
        return true;
    }

    internal static bool Active(LawnApp app) => app.mGameScene == GameScenes.Playing &&
        app.mBoard is { mPaused: false, mTimeStopCounter: 0, mSeedBank: not null,
                        mCursorObject: not null } board && board.CanInteractWithBoardButtons() &&
        !app.mEasyPlantingCheat && !board.HasLevelAwardDropped() &&
        (app.IsAdventureMode() || app.IsQuickPlayMode() || app.IsSurvivalMode());

    // Every exact lease is cooperative. Native debugging fast/slow motion
    // is not script pacing: reject or revoke the lease, never park Update.
    private bool CanCooperate(LawnApp app)=>!GlobalStaticVars.gFastMo&&!GlobalStaticVars.gSlowMo&&
        app.mLoadingThreadCompleted&&app.mLoaded&&(BackgroundClaimed||app.mWidgetManager.mHasFocus);
    private int syncPaceMilli=CooperativeTick.DefaultPaceMilli;
    private sealed record PreparedTick(Board Board,long Epoch,int Tick,Func<string,object> Request,
        Func<bool> Lease,Action<bool> Finish);
    private PreparedTick prepared;
    private Board interruptedBoard;
    private int interruptedTick;
    internal bool TakeInterruptedPrelude(LawnApp app)
    {
        var board=interruptedBoard;interruptedBoard=null;
        return board!=null&&ReferenceEquals(board,app.mBoard)&&board.mMainCounter==interruptedTick;
    }
    private readonly CooperativeTick coopClock=new(Stopwatch.Frequency);
    internal bool HasPreparedTick=>prepared!=null;
    internal bool HasCooperativeLease=>syncArmed&&syncEpoch>=0;
    internal void WaitForCooperativeInput()
    {
        long start=ExactPerf.Start();channel.WaitBriefly();ExactPerf.End("coopWait",start,prepared?.Tick??-1);
    }
    internal void MarkCommitStart()
    {
        if(HasCooperativeLease){
            long now=Stopwatch.GetTimestamp();coopClock.MarkActualStart(now);
            ExactPerf.Point("clockMark",now,inputTick);
        }
        else coopClock.Reset();
    }
    internal void CancelPrepared(string reason)
    {
        var h=prepared;
        if(h==null)return;
        prepared=null;interruptedBoard=h.Board;interruptedTick=h.Tick;
        syncArmed=false; syncRelease=false; coopClock.Reset();
        // A request which already received a native receipt is never replayed.
        // Reject one still outstanding rather than executing it on stale state.
        channel.Poll(_=>Protocol.Error(reason)); h.Finish(false);
    }
    internal CooperativeTick.Outcome PumpHeldRequests(LawnApp app,bool physicalDown)
    {
        var h=prepared??throw new InvalidOperationException("no prepared exact tick");
        bool valid=!channel.Ended&&ReferenceEquals(h.Board,app.mBoard)&&h.Tick==app.mBoard?.mMainCounter&&
            h.Epoch==protocol.Epoch&&Active(app)&&!physicalDown&&CanCooperate(app);
        if(!valid){
            if(BackgroundEngaged&&(physicalDown||ReferenceEquals(h.Board,app.mBoard)&&h.Board.mPaused))
                RevokeBackgroundOwner(app,physicalDown?"user-local-capture":"game-paused");
            else CancelPrepared(physicalDown?"user-dragging":"sync-lease-invalidated");
            return CooperativeTick.Outcome.Cancel;
        }
        // Poll, do not park the game thread inside a held turn. Each callback
        // serves at most four requests; the existing 96-request total remains.
        for(int i=0;i<4&&syncArmed&&!syncRelease&&syncRequests<SyncRequestsPerTick&&h.Lease();i++){
            if(!channel.Poll(h.Request))break;
            syncRequests++;
        }
        if(!syncArmed){
            // sync end is a real release. Finish the already-prepared native
            // turn once, not once now and again on the next framework Update.
            prepared=null;h.Finish(true);return CooperativeTick.Outcome.Commit;
        }
        var outcome=coopClock.Assess(Stopwatch.GetTimestamp(),true,syncRelease,h.Lease(),syncRequests<SyncRequestsPerTick,syncPaceMilli);
        if(outcome==CooperativeTick.Outcome.Cancel){
            // Valid board, but controller timed out / exceeded request budget.
            // Disarm and resume ordinary gameplay WITHOUT re-stepping the prelude.
            prepared=null;syncArmed=false;syncRelease=false;coopClock.Reset();
            if(BackgroundClaimed)RevokeBackgroundOwner(app,"sync-lease-expired");
            channel.Poll(_=>Protocol.Error("sync-lease-expired"));h.Finish(true);
            return CooperativeTick.Outcome.Commit;
        }
        else if(outcome==CooperativeTick.Outcome.Commit){prepared=null;h.Finish(true);}
        return outcome;
    }

    // Real window focus is independent of explicitly owned background
    // operation. Foreground-only sessions keep their original focus gate.
    private bool desktopUnfocused;
    internal void DesktopLostFocus(LawnApp app)
    {
        desktopUnfocused=true;
        if(BackgroundRunEnabled){
            keyEdges.Clear();pendingPress.Clear(); // no game key capture from other windows
            if(BackgroundEngaged&&HasLocalCapture(app))RevokeBackgroundOwner(app,"user-local-capture");
            return;
        }
        InvalidateControl(app,"sync-focus-lost");
        RejectUnfocusedRequest();
    }
    internal void RevokeBackgroundOwner(LawnApp app,string reason)
    {
        if(!backgroundMode||backgroundRevoked)return;
        backgroundRevocationContext=new {
            scene=app.mGameScene.ToString(),tick=app.mBoard?.mMainCounter,focused=!desktopUnfocused,
            claimed=backgroundClaimed,engaged=backgroundEngaged,localCapture=HasLocalCapture(app),
            paused=app.mBoard?.mPaused,loaded=app.mLoaded
        };
        backgroundRevoked=true;backgroundRevocation=reason;
        backgroundClaimed=false;backgroundEngaged=false;
        InvalidateControl(app,"background-owner-revoked");
    }
    private void InvalidateControl(LawnApp app,string reason)
    {
        CancelPrepared(reason);
        syncArmed=false;syncRelease=false;coopClock.Reset();ClearBoardKeys();
        var b=app.mBoard;int tick=b?.mMainCounter??0;
        protocol.Step(b,false,tick,_=>throw new InvalidOperationException("inactive input"));
        waves?.Step(b,protocol.Epoch,false,tick,b?.mCurrentWave??0,b?.mNumWaves??0,_=>"inactive");
        ordinary?.Epoch(protocol.Epoch);autoCollect=null;
#if PVZ_AVZ_PRIVATE_COMPAT
        AbortPrivateWavelength(tick);ClearPrivateFreeze();ClearPrivateMaid();ClearPrivateScopedMods();
#endif
    }
    private void RejectUnfocusedRequest()=>channel.Poll(_=>Protocol.Error("desktop-unfocused"));
    internal void DesktopRegainedFocus()
    {
        if(!desktopUnfocused)return;
        if(!BackgroundRunEnabled&&!backgroundRevoked)RejectUnfocusedRequest();
        desktopUnfocused=false;keyEdges.Clear();pendingPress.Clear();
    }
    // A user takeover is terminal for this parent's authorization. Retain
    // diagnostics and already-produced receipts, never permit a re-arm.
    private object RevokedRequest(string s,LawnApp app)
    {
        int tick=app.mBoard?.mMainCounter??0;
        if(s=="background state")return BackgroundState();
        if(s=="sync status")return new {ok=true,armed=false,held=false,epoch=protocol.Epoch,tick};
        if(s=="sync end"){ExactPerf.SessionEnd();return new {ok=true,result="ended"};}
        if(s.StartsWith("v1 result ",StringComparison.Ordinal))return protocol.Request(s.Substring(3),_=>null);
        if(s.StartsWith("ack ",StringComparison.Ordinal))return waves.Request(s,()=>null);
        return new {ok=false,error="background-owner-revoked",reason=backgroundRevocation,revocation=backgroundRevocationContext};
    }
    // A hidden or never-focused window may no longer advance after handoff.
    // Service terminal diagnostics without advancing gameplay or accepting actions.
    internal void PollRevoked(LawnApp app)
    {
        if(!backgroundRevoked)return;
        if(channel.Ended){protocol.Disconnect();autoCollect=null;hud?.Dispose();hud=null;Instance=null;return;}
        channel.Poll(s=>RevokedRequest(s,app));
    }
    internal void BeforeUpdate(LawnApp app)
    {
        if (channel.Ended)
        {
#if PVZ_AVZ_PRIVATE_COMPAT
            AbortPrivateWavelength(app.mBoard?.mMainCounter??0);ClearPrivateScopedMods();ClearPrivateMaid();
#endif
            protocol.Disconnect();autoCollect=null;hud?.Dispose();hud=null;Instance=null;return;
        }
        if(backgroundRevoked){channel.Poll(s=>RevokedRequest(s,app));return;}
        if(desktopUnfocused&&!BackgroundRunEnabled){RejectUnfocusedRequest();return;}
        Board b = app.mBoard;
        bool active=Active(app);
        int tick=b?.mMainCounter ?? 0;
        if(waves!=null&&!ReferenceEquals(inputBoard,b))boardSession++;
        if(waves!=null&&(!ReferenceEquals(inputBoard,b)||inputTick!=tick))
        {inputBoard=b;inputTick=tick;scriptedInput=false;}
        legacyScope?.Observe(b,b?.mChallenge?.mSurvivalStage??-1,app.mGameScene==GameScenes.ZombiesWon,
            active&&b?.mCurrentWave==20,b!=null&&(b.mNextSurvivalStageCounter>0||b.mLevelComplete));
        protocol.Step(b, active, tick, input => {
            if(waves!=null)scriptedInput=true;
            return Dispatch(app,input);
        });
        if (waves!=null)
        {
            bool intro=b!=null&&app.mGameScene==GameScenes.LevelIntro;
            bool chooser=intro&&app.mSeedChooserScreen!=null&&app.mPlayerInfo!=null;
            ordinary.Epoch(protocol.Epoch);
#if PVZ_AVZ_PRIVATE_COMPAT
            if(privateMaidMode!=0&&(!active||privateMaidEpoch!=protocol.Epoch))ClearPrivateMaid();
            FinishPrivateWavelength(b,tick,active);
            CapturePrivateTerminalRead(app,b,active,tick);
            ObserveLegacyInitialReady(app,b,active,tick);
            if(privateScopedMods!=0)
            {
                if(!ReferenceEquals(privateModsBoard,b)||(!active&&privateModsEverActive)||
                   (app.mGameScene is not (GameScenes.LevelIntro or GameScenes.Playing)))ClearPrivateScopedMods();
                else
                {
                    if(active)privateModsEverActive=true;
                    if(authorOptimization.Enabled!=0&&(b.mChallenge==null||!authorOptimization.Observe(b,protocol.Epoch,b.mChallenge.mSurvivalStage,
                        app.mGameScene==GameScenes.LevelIntro,active,privateScenarioAllowed,syncArmed&&!backgroundRevoked)))ClearPrivateScopedMods();
                }
            }
#endif
            if(boardKeys.Count>0&&(!active||keyEpoch!=protocol.Epoch))ClearBoardKeys();
            if(effectsEnabled&&effectEpoch!=protocol.Epoch){effectsEnabled=false;plantEffects.Clear();}
            if(cobImpactsEnabled&&cobImpactEpoch!=protocol.Epoch){cobImpactsEnabled=false;cobImpacts.Clear();}
            hud?.Observe(protocol.Epoch,tick,active);
            string Perform(WaveControl.Op op)=>op.Verb=="shovel"?(ordinary.Reserved(op.Args[0],op.Args[1])?"cob-reservation-unsupported":Shovel(app,op.Args)):op.Verb=="cobshovel"?(ordinary.Reserved(op.Args[0],op.Args[1])?"cob-reservation-unsupported":Shovel(app,new[]{op.Args[0],op.Args[1],(int)SeedType.Cobcannon,op.Args[2]},true)):
                op.Verb=="cardany"?PlantAny(app,op.Args):op.Verb=="coffeeid"?CoffeeIdentity(app,op.Args):op.Verb=="collectcfg"?ConfigureCollect(op.Args[0],op.Args[1],op.Args[2]):ordinary.Apply(app,op,card=>Plant(app,card));
            waves.Step(b,protocol.Epoch,active,tick,b?.mCurrentWave??0,b?.mNumWaves??0,card=>Plant(app,card),
                CommittedWaveGate.Read(app,active),chooser,Perform,intro,markAttempt);
            if(active)ordinary.After(app,card=>{scriptedInput=true;return Plant(app,card);});
            if(syncArmed&&syncEpoch>=0&&(!active||syncEpoch!=protocol.Epoch||!CanCooperate(app))){
                syncArmed=false;ClearBoardKeys();coopClock.Reset();
#if PVZ_AVZ_PRIVATE_COMPAT
                AbortPrivateWavelength(tick);ClearPrivateFreeze();ClearPrivateMaid();ClearPrivateScopedMods();
#endif
            }
            syncRelease=false;syncRequests=0;
            long syncDeadline=0;
            object Request(string s)
            {
                long start=ExactPerf.Start();
                try{return DispatchRequest(s);}
                finally{ExactPerf.End("rpcService",start,tick);}
            }
            object DispatchRequest(string s)
            {
                if(s=="background state")return BackgroundState();
                if(s=="background claim"){
                    if(!BackgroundRunEnabled)return Protocol.Error("background-mode-not-authorized");
                    if(HasLocalCapture(app)||b?.mCursorObject is {} cursor&&cursor.mCursorType!=CursorType.Normal)
                        return Protocol.Error("user-dragging");
                    backgroundClaimed=true;backgroundEngaged=true;
                    return new {ok=true,result="owned",profile="background-owned-v1"};
                }
                if(s=="avz-legacy-exact-roster-info")
                    return legacyExactRoster!=null
                        ?new {ok=true,profile=LegacyExactRosterProfile,isolatedOnly=true,altersWavePlan=true}
                        :Protocol.Error("legacy-exact-roster-disabled");
                if(backgroundMode&&!BackgroundClaimed&&s!="capabilities"&&s!="sync pacing")
                    return Protocol.Error("background-owner-required");
                if(s=="avz-legacy-exact-roster-current"||s.StartsWith("avz-legacy-exact-roster-config ",StringComparison.Ordinal)||s.StartsWith("avz-legacy-exact-roster-config-bound ",StringComparison.Ordinal))
                {
                    if(legacyExactRoster==null||!BackgroundClaimed)return Protocol.Error("legacy-exact-roster-disabled");
                    if(s=="avz-legacy-exact-roster-current")
                        return legacyExactRoster.Current(app,protocol.Epoch,tick,LegacyExactRosterProfile);
                    bool bound=s.StartsWith("avz-legacy-exact-roster-config-bound ",StringComparison.Ordinal);
                    if(legacyExactRoster.Poisoned||b?.mChallenge==null)return Protocol.Error("legacy-roster-scope-lost");
                    int budget=1;
                    if(bound)
                    {
                        var fields=s.Split(' ',5,StringSplitOptions.RemoveEmptyEntries);
                        if(fields.Length!=5||!int.TryParse(fields[3],NumberStyles.None,CultureInfo.InvariantCulture,out budget)||!long.TryParse(fields[1],NumberStyles.None,CultureInfo.InvariantCulture,out long bs)||bs!=boardSession||
                           !long.TryParse(fields[2],NumberStyles.None,CultureInfo.InvariantCulture,out long ticket)||deckRoster?.Matches(app,ticket)!=true)
                            return Protocol.Error("legacy-roster-stale-chooser-ticket");
                        s="avz-legacy-exact-roster-config "+fields[4];
                    }
                    if(!legacyScope.Allows(b,b.mChallenge.mSurvivalStage,bound,budget))return Protocol.Error("legacy-roster-not-natural-next-chooser");
                    bool prior=legacyExactRoster.ConfiguredFor(b);
                    var exactReply=legacyExactRoster.ConfigureExact(app,s,protocol.Epoch,tick,()=>deckRoster?.Invalidate(),LegacyExactRosterProfile,legacyScope.IsNaturalRepick(b,b.mChallenge.mSurvivalStage));
                    if(!prior&&legacyExactRoster.ConfiguredFor(b))
                        legacyScope.Committed(b,b.mChallenge.mSurvivalStage,budget);
                    return exactReply;
                }
                // If re-rendering the exact preview failed, do not proceed with
                // damaged chooser or an implicitly natural plan. Restart only.
                if(legacyExactRoster?.Poisoned==true&&s!="sync end"&&s!="roundstate")
                    return Protocol.Error("legacy-exact-roster-invalidated-restart");
#if PVZ_AVZ_PRIVATE_COMPAT
                if(s=="avz-debug-legacy-initial-load"||s.StartsWith("avz-debug-legacy-initial-load ",StringComparison.Ordinal))
                    return LegacyInitialLoadRequest(app,s);
                if(s=="avz-debug-loss-save-ring"||s.StartsWith("avz-debug-loss-save-ring ",StringComparison.Ordinal))
                    return PrivateLossSaveRingRequest(app,s);
                if(s=="avz-debug-no-save-exit"||s.StartsWith("avz-debug-no-save-exit ",StringComparison.Ordinal))
                    return PrivateNoSaveExitRequest(app,s);
                if(s=="avz-debug-terminal"||s.StartsWith("avz-debug-terminal ",StringComparison.Ordinal))
                    return PrivateTerminalReadRequest(app,s,active,tick);
                if(s=="avz-debug-save-ring"||s.StartsWith("avz-debug-save-ring ",StringComparison.Ordinal))
                    return NativeSaveRingRequest(app,s);
                if(s.StartsWith("avz-debug-freeze ",StringComparison.Ordinal)||s.StartsWith("avz-debug-heartbeat ",StringComparison.Ordinal)||s.StartsWith("avz-debug-resume ",StringComparison.Ordinal))
                    return PrivateFreezeRequest(app,s,active,tick,ref syncDeadline);
                if(PrivateFrozen&&s!="sync status"&&s!="sync end")return Protocol.Error("private-freeze-input-blocked");
                if(s=="avz-debug-wavelength-info"||s.StartsWith("avz-debug-wavelength ",StringComparison.Ordinal))return PrivateWavelengthRequest(app,s,active,tick);
                if(privateTimingPoisoned&&s!="sync end"&&s!="roundstate")return Protocol.Error("private-wavelength-scenario-invalidated");
                if(s.StartsWith("avz-debug-wavelength-frame ",StringComparison.Ordinal))
                {
                    string requested=s.Substring("avz-debug-wavelength-frame ".Length);
                    if(!privateAvzCompatibility||!privateScenarioAllowed||!privateWavelengthAllowed||!IsFrameCommand(requested))
                        return Protocol.Error("private-wavelength-disabled");
                    if(!active)return Protocol.Error("inactive");
                    if(!syncArmed||syncRelease)return Protocol.Error("private-wavelength-requires-held");
                    var view=PrivateScopedFlag(app.mBoard,2)?privateFogFrame:privateTimingFrame;
                    return Frame(app,requested,active,tick,view,PrivateTimingLead(app.mBoard));
                }
                if(s=="avz-debug-exact-roster-info")return privateAvzCompatibility&&privateScenarioAllowed?new {ok=true,profile="private-avz-exact-roster-v1",isolatedOnly=true,altersWavePlan=true}:Protocol.Error("private-scenario-disabled");
                if(s.StartsWith("avz-debug-exact-roster-config ",StringComparison.Ordinal))
                    return privateAvzCompatibility&&privateScenarioAllowed?privateRosterScenario.ConfigureExact(app,s,protocol.Epoch,tick,()=>deckRoster?.Invalidate()):Protocol.Error("private-scenario-disabled");
                if(s=="avz-debug-roster-info")
                    return privateAvzCompatibility&&privateScenarioAllowed?new {ok=true,profile="private-avz-native-roster-v1",isolatedOnly=true}:Protocol.Error("private-scenario-disabled");
                if(s=="avz-debug-roster-current"||s.StartsWith("avz-debug-roster-config ",StringComparison.Ordinal))
                {
                    if(!privateAvzCompatibility||!privateScenarioAllowed)return Protocol.Error("private-scenario-disabled");
                    if(s=="avz-debug-roster-current")return privateRosterScenario.Current(app,protocol.Epoch,tick);
                    return privateRosterScenario.Configure(app,s,protocol.Epoch,tick,()=>deckRoster?.Invalidate());
                }
                if(privateRosterScenario.Poisoned&&s!="sync end"&&s!="roundstate")return Protocol.Error("private-scenario-invalidated-restart");
                if(s.StartsWith("avz-debug-fresh-legality ",StringComparison.Ordinal)){
                    var words=s.Split(' ',StringSplitOptions.RemoveEmptyEntries);
                    if(words.Length!=3||!long.TryParse(words[1],NumberStyles.None,CultureInfo.InvariantCulture,out long e)||
                        !int.TryParse(words[2],NumberStyles.None,CultureInfo.InvariantCulture,out int at)||
                        e!=protocol.Epoch||at!=tick||!active||!OriginalFoglessEffectsAllowed(app)||!PrivateFoglessHeldRejectAllowed(app))
                        return Protocol.Error("strict-legality-not-current-or-not-authorized");
                    if(strictFreshEpoch!=e||strictFreshTick!=at){strictFreshEpoch=e;strictFreshTick=at;strictFreshReads=0;}
                    if(strictFreshReads>=16)return Protocol.Error("strict-legality-frame-read-budget");
                    ++strictFreshReads;
                    // Capture after a proved terminal same-tick ordinary action.
                    // Its dedicated cache neither advances the simulation nor
                    // invalidates the decision stream's retained delta base.
                    strictFreshLegalityFrame.Clear();
                    return Frame(app,"frame-reject",active,tick,strictFreshLegalityFrame);
                }
                if(s.StartsWith("avz-debug-frame ",StringComparison.Ordinal))
                {
                    string requested=s.Substring("avz-debug-frame ".Length);
                    if(!PrivateScopedFlag(app.mBoard,2)||!IsFrameCommand(requested))return Protocol.Error("private-frame-fogless-disabled");
                    if(!active)return Protocol.Error("inactive");
                    if(!syncArmed||syncRelease)return Protocol.Error("private-frame-fogless-disabled");
                    return Frame(app,requested,active,tick,privateFogFrame);
                }
                if(s=="avz-debug-startup-sun"||s.StartsWith("avz-debug-startup-sun ",StringComparison.Ordinal))
                    return PrivateStartupSunRead(app,s,active,tick);
                if(s=="avz-debug-mods-info"||s.StartsWith("avz-debug-mods ",StringComparison.Ordinal))return PrivateModsRequest(app,s,active,tick);
                if(s=="avz-debug-ash-timing-info"||s.StartsWith("avz-debug-ash-timing ",StringComparison.Ordinal))return OriginalAshTimingRequest(app,s,active,tick);
                if(s=="avz-debug-grid-info"||s.StartsWith("avz-debug-grid ",StringComparison.Ordinal))return PrivateGridRead(app,s,active,tick);
                if(s=="avz-debug-removal-info"||s.StartsWith("avz-debug-removal ",StringComparison.Ordinal))
                    return PrivateHeldRemovalRead(app,s,active,tick);
                if(s=="avz-debug-zombieextras-info"||s.StartsWith("avz-debug-zombieextras ",StringComparison.Ordinal))return PrivateZombieExtrasRead(app,s,active,tick);
                if(s.StartsWith("avz-debug-slotjournal ",StringComparison.Ordinal)){
                    // Read only the journal initialized by the actual first-party empty-board setup.
                    // No protocol action can initialize it or synthesize an origin.
                    var w=s.Split(' ',StringSplitOptions.RemoveEmptyEntries);
                    if(w.Length!=4||!long.TryParse(w[1],NumberStyles.None,CultureInfo.InvariantCulture,out long se)||
                       !int.TryParse(w[2],NumberStyles.None,CultureInfo.InvariantCulture,out int st)||
                       !int.TryParse(w[3],NumberStyles.None,CultureInfo.InvariantCulture,out int cursor)||
                       se!=protocol.Epoch||st!=tick||!active||!OriginalFoglessEffectsAllowed(app)||!PrivateFoglessHeldRejectAllowed(app))
                        return Protocol.Error("slotjournal-not-authorized-or-stale");
                    return app.mBoard.ReadPlantJournal(cursor,se,st)??Protocol.Error("slotjournal-origin-or-event-proof-unavailable");
                }
                if(s.StartsWith("avz-debug-zombieslotjournal ",StringComparison.Ordinal)){
                    // Read only the journal initialized by the actual first-party empty-board setup.
                    // No protocol action can initialize it or synthesize an origin.
                    var w=s.Split(' ',StringSplitOptions.RemoveEmptyEntries);
                    if(w.Length!=4||!long.TryParse(w[1],NumberStyles.None,CultureInfo.InvariantCulture,out long se)||
                       !int.TryParse(w[2],NumberStyles.None,CultureInfo.InvariantCulture,out int st)||
                       !int.TryParse(w[3],NumberStyles.None,CultureInfo.InvariantCulture,out int cursor)||
                       se!=protocol.Epoch||st!=tick||!active||!OriginalFoglessEffectsAllowed(app)||!PrivateFoglessHeldRejectAllowed(app))
                        return Protocol.Error("zombieslotjournal-not-authorized-or-stale");
                    return app.mBoard.ReadZombieJournal(cursor,se,st)??Protocol.Error("zombieslotjournal-origin-or-event-proof-unavailable");
                }
                if(s=="avz-debug-plantdetails-info"||s.StartsWith("avz-debug-plantdetails ",StringComparison.Ordinal))return PrivatePlantDetailsRead(app,s,active,tick);
                if(s=="avz-debug-entity-info"||s.StartsWith("avz-debug-entities ",StringComparison.Ordinal)||s.StartsWith("avz-debug-estimate ",StringComparison.Ordinal))
                    return PrivateEntityRead(app,s,active,tick);
                if(s=="avz-debug-maid-info"||s.StartsWith("avz-debug-maid ",StringComparison.Ordinal))
                    return PrivateMaidRequest(app,s,active,tick);
#endif
                if(s=="sync pacing")
                    return new {ok=true,profile="cooperative-v2",defaultUs=10000,minimumUs=1000,
                        minPaceMilli=CooperativeTick.MinPaceMilli,maxPaceMilli=CooperativeTick.MaxPaceMilli};
                if(s=="sync arm")
                {
                    if(syncArmed||(!active&&!intro)||!CanCooperate(app))return Protocol.Error("sync-unavailable");
                    syncPaceMilli=CooperativeTick.DefaultPaceMilli;coopClock.Reset();
                    if(BackgroundClaimed)backgroundEngaged=true;
                    syncArmed=true;syncEpoch=active?protocol.Epoch:-1;syncTicks=0;
                    return new {ok=true,result="armed",epoch=syncEpoch,tick};
                }
                if(s=="sync end") {
                    ExactPerf.SessionEnd();
#if PVZ_AVZ_PRIVATE_COMPAT
                    AbortPrivateWavelength(tick);ClearPrivateFreeze();ClearPrivateMaid();ClearPrivateScopedMods();ClearPrivateTerminalRead();
#endif
                    syncArmed=false;syncRelease=true;ClearBoardKeys();return new {ok=true,result="ended"};}
                if(s=="sync status")return new {ok=true,armed=syncArmed,held=syncArmed&&active&&!syncRelease,epoch=protocol.Epoch,tick};
                if(s.StartsWith("sync ",StringComparison.Ordinal))
                {
                    if(!syncArmed||!active||syncRelease)return Protocol.Error("sync-unavailable");
                    var f=s.Split(' ',StringSplitOptions.RemoveEmptyEntries);
                    if(f.Length==4&&f[1]=="advance")
                        return Protocol.Error("sync-explicit-pace-required");
                    if((f.Length==4&&f[1]=="intent")||(f.Length==5&&f[1]=="advance"))
                    {
                        bool intent=f[1]=="intent";
                        if(prepared==null)
                            return Protocol.Error("sync-native-pace-unavailable");
                        if(!long.TryParse(f[2],NumberStyles.None,CultureInfo.InvariantCulture,out long e)||e!=protocol.Epoch||
                           !int.TryParse(f[3],NumberStyles.None,CultureInfo.InvariantCulture,out int n)||n!=tick)return Protocol.Error("sync-stale-observation");
                        int pace=CooperativeTick.DefaultPaceMilli;
                        if(f.Length==5&&(!int.TryParse(f[4],NumberStyles.None,CultureInfo.InvariantCulture,out pace)||
                           pace is <CooperativeTick.MinPaceMilli or >CooperativeTick.MaxPaceMilli))
                            return Protocol.Error("sync-invalid-pace");
                        syncPaceMilli=pace;syncRelease=true;
                        // "released" confirms only that no more same-tick work
                        // is allowed, never that Board.Update already ran.
                        return new {ok=true,result=intent?"released":"advanced",epoch=e,tick=n};
                    }
                    if(f.Length>=5&&f[1]=="nowop")return waves.ExactNow(f,card=>Plant(app,card),Perform,markAttempt);
                    if(f.Length>=5&&(f[1]=="cardproof"||f[1]=="cardview")){
                        int? plantIdentity=null; object plantView=null;
                        bool wantView=f[1]=="cardview";
                        return waves.ExactNow(f,card=>PlantWithProof(app,card,out plantIdentity,wantView,out plantView),
                            Perform,markAttempt,()=>plantIdentity,wantView?()=>plantView:null);
                    }
                    return Protocol.Error("invalid-sync-command");
                }
#if PVZ_AVZ_PRIVATE_COMPAT
                if(s=="avz-debug-info"||s.StartsWith("avz-debug-read ",StringComparison.Ordinal)||s.StartsWith("avz-debug-capture ",StringComparison.Ordinal))
                    return PrivateAvzRead(app,s,active,tick);
#endif
                if(s.StartsWith("menu ",StringComparison.Ordinal))return NativeMenuRequest(app,s);
                if(s.StartsWith("boardkeys ",StringComparison.Ordinal))return BoardKeyRequest(s,active,tick);
                if(s.StartsWith("effects ",StringComparison.Ordinal))return PlantEffectRequest(app,s,active,tick);
                if(s.StartsWith("cobimpacts ",StringComparison.Ordinal))return CobImpactRequest(s,active,tick);
                if(s.StartsWith("hud ",StringComparison.Ordinal)){
                    var a=s.Split(' ',StringSplitOptions.RemoveEmptyEntries);
                    if(a.Length==2&&a[1]=="enable"){hud??=new ScriptHud();hud.Observe(protocol.Epoch,tick,active);return hud.Status();}
                    if(a.Length==2&&a[1]=="disable"){hud?.Dispose();hud=null;return new {ok=true,enabled=false};}
                    if(a.Length==4&&a[1]=="original-map")
                    {
                        // Display-only observation, same current board/widget
                        // coordinate and scale used by ordinary input.
                        if(hud==null||!active||!syncArmed||syncRelease||b==null)return Protocol.Error("hud-map-requires-held-native-board");
                        if(!long.TryParse(a[2],NumberStyles.None,CultureInfo.InvariantCulture,out long e)||e!=protocol.Epoch||
                           !int.TryParse(a[3],NumberStyles.None,CultureInfo.InvariantCulture,out int t)||t!=tick)return Protocol.Error("hud-map-stale");
                        var pos=b.GetAbsPos();var screen=app.mScreenScales;
                        if(screen==null||!float.IsFinite(Constants.S)||Constants.S<=0||!float.IsFinite(screen.mScaleFactor)||screen.mScaleFactor<=0||
                           app.mWidth<=0||app.mHeight<=0||screen.mWidth<=0||screen.mHeight<=0)return Protocol.Error("hud-map-unavailable");
                        return new {ok=true,profile="original-lawn-hud-map-v1",epoch=e,tick= t,
                            boardX=(int)pos.x,boardY=(int)pos.y,boardScale=Constants.S,
                            canvasWidth=app.mWidth,canvasHeight=app.mHeight,
                            screenWidth=screen.mWidth,screenHeight=screen.mHeight,screenScale=screen.mScaleFactor,
                            screenX=screen.mTransX,screenY=screen.mTransY};
                    }
                    return hud?.Request(a)??Protocol.Error("hud-disabled");
                }
                return s=="autocollect"||s.StartsWith("autocollect ",StringComparison.Ordinal)?CollectRequest(s):
                    s.StartsWith("deck",StringComparison.Ordinal)?DeckRequest(app,s):IsFrameCommand(s)?Frame(app,s,active,tick):
                    s=="cobs"?new {ok=true,cobs=CobControl.VisibleCobs(app)}:s=="roundstate"?RoundState(app,b,active):
                    s.StartsWith("v1 ",StringComparison.Ordinal)?protocol.Request(s.Substring(3),page=>Snapshot(app,page)):waves.Request(s,()=>Snapshot(app,0,true));
            }
            // A chooser-prearmed lease becomes bound to the already-stepped
            // active native epoch before ANY observation request can be polled.
            // Otherwise the first held frame can cache an unavailable private
            // rejection table while the lease still carries chooser epoch -1.
            if(InputDiag)InputTrace(app,"held-check",tick);
            if(syncArmed&&active&&syncEpoch<0)syncEpoch=protocol.Epoch;
            if(!(syncArmed&&active&&CanCooperate(app)))
                channel.Poll(Request);
            if(syncArmed&&active)
            {
                if(syncEpoch<0)syncEpoch=protocol.Epoch;
                if(syncEpoch!=protocol.Epoch||!CanCooperate(app)||++syncTicks>SyncTickLimit)syncArmed=false;
                else
                {
                    if(syncDeadline==0)syncDeadline=Stopwatch.GetTimestamp()+2*Stopwatch.Frequency;
                    bool Lease()
                    {
                        long now=Stopwatch.GetTimestamp();
#if PVZ_AVZ_PRIVATE_COMPAT
                        if(PrivateFrozen)return PrivateFreezeLease(now);
#endif
                        return now<syncDeadline;
                    }
                    // Protocol/waves/ordinary and the app prelude ran ONCE.
                    // Always suspend into the cooperative continuation. There
                    // is no blocking fallback when the lease becomes invalid.
                    coopClock.BeginIfNeeded(Stopwatch.GetTimestamp());
                    prepared=new PreparedTick(b,protocol.Epoch,tick,Request,Lease,commit=>{
#if PVZ_AVZ_PRIVATE_COMPAT
                        ClearPrivateFreeze();
#endif
                        if(!syncArmed){ClearBoardKeys();
#if PVZ_AVZ_PRIVATE_COMPAT
                            AbortPrivateWavelength(tick);ClearPrivateMaid();ClearPrivateScopedMods();
#endif
                        }
                        if(commit&&!channel.Ended&&autoCollect?.Enabled==true)
                            autoCollect.Step(app,protocol.Epoch,tick,active,scriptedInput,CollectVerified,DropVisibility);
                    });
                    return;
                }
                if(!syncArmed){ClearBoardKeys();
#if PVZ_AVZ_PRIVATE_COMPAT
                    AbortPrivateWavelength(tick);ClearPrivateMaid();if(active)ClearPrivateScopedMods();
#endif
                }
            }
            if(!channel.Ended&&autoCollect?.Enabled==true)
                autoCollect.Step(app,protocol.Epoch,tick,active,scriptedInput,CollectVerified,DropVisibility);
            return;
        }
        channel.Poll(s => protocol.Request(s, page => Snapshot(app,page)));
    }

    // Read-only native survival lifecycle. An epoch alone cannot distinguish
    // a pause from a genuine repick: the Board persists across survival rounds.
    private object RoundState(LawnApp app,Board b,bool active)
    {
        bool survival=b?.mChallenge!=null&&app.IsSurvivalMode();
        bool choosing=survival&&app.mGameScene==GameScenes.LevelIntro&&app.mSeedChooserScreen!=null&&
            ReferenceEquals(app.mSeedChooserScreen.mBoard,b);
        string phase=b==null?"no-board":app.mGameScene==GameScenes.ZombiesWon?"lost":
            choosing?"chooser":survival&&(b.mNextSurvivalStageCounter>0||b.mLevelComplete)?"transition":
            active?"playing":app.mGameScene==GameScenes.LevelIntro?"intro":"inactive";
        // Terminal evidence independent of temporary pauses or modal input.
        string fightEnd=b==null?"board-departed":app.mGameScene==GameScenes.ZombiesWon?"lost":
            survival&&(b.mNextSurvivalStageCounter>0||b.mLevelComplete)?"survival-transition":
            app.mGameScene==GameScenes.Award||(!survival&&b.HasLevelAwardDropped())?"completed":null;
        return new {ok=true,boardSession=b==null?(long?)null:boardSession,mode=app.mGameMode.ToString(),
            survival,round=survival?(int?)b.mChallenge.mSurvivalStage:null,wave=b?.mCurrentWave??0,
            phase,active,epoch=protocol.Epoch,tick=b?.mMainCounter??0,fightEnd};
    }

    private object DeckRequest(LawnApp app,string line)
    {
        if(line=="deckroster"||line.StartsWith("deckroster ",StringComparison.Ordinal))
        {
            // Only the opt-in bound chooser action namespace may perform input.
            if(line.StartsWith("deckroster action ",StringComparison.Ordinal))scriptedInput=true;
            return (deckRoster??=new DeckRoster()).Request(app,line,legacyScope?.IsNaturalRepick(app.mBoard,app.mBoard?.mChallenge?.mSurvivalStage??-1)==true);
        }
        if(line!="deckstate")scriptedInput=true;
        return DeckControl.Request(app,line);
    }

    private string ConfigureCollect(int enabled,int interval,int mask)
    {
        if(!AutoCollect.Valid(enabled,interval,mask))return "invalid-autocollect-config";
        scriptedInput=true;
        (autoCollect??=new AutoCollect()).Configure(enabled,interval,mask);
        return "configured";
    }

    private object CollectRequest(string line)
    {
        var fields=line.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        if(fields.Length==2&&fields[1]=="status")return AutoCollect.Status(autoCollect);
        if(!AutoCollect.Parse(fields,out int enabled,out int interval,out int mask))
            return Protocol.Error("invalid-autocollect-config");
        ConfigureCollect(enabled,interval,mask);
        return autoCollect.Configured();
    }

    private static string CollectVerified(LawnApp app,Coin coin)
    {
        // Dispatch performs real WidgetManager click and verifies the hit's identity.
        // Only accept a transition of this very object, never a currency delta.
        Board board=app.mBoard;
        if(!Active(app)||!AutoCollect.Eligible(coin,AutoCollect.OrdinaryMask)||!board.mCoins.Contains(coin))
            return "collect-unavailable";
        if(app.IsStormyNightLevel()||app.mGameMode==GameMode.ChallengeInvisighoul||
            (board.StageHasFog()&&!ClearDrop(board,coin,OrdinaryGridVisibility.CaptureColumns(app,board))))return "occluded";
        return LiveCollect(app,coin);
    }

    internal void DrawHud(Graphics g){hud?.Draw(g);}

    private static bool IsFrameCommand(string command)
    {
        var verb=command.Split(' ',2)[0];
        if(verb.EndsWith("-drops",StringComparison.Ordinal))verb=verb[..^6];
        if(verb.EndsWith("-gc",StringComparison.Ordinal))verb=verb[..^3];
        if(verb.EndsWith("-pg",StringComparison.Ordinal))verb=verb[..^3];
        if(verb.EndsWith("-cobs",StringComparison.Ordinal))verb=verb[..^5];
        return verb is "frame" or "frame-grid" or "frame-reject" or "frame-public"
            or "frame-hp" or "frame-grid-hp" or "frame-reject-hp" or "frame-public-hp";
    }

    private object Frame(LawnApp app,string command,bool active,int tick,VisibleFrame view=null,int? leadOverride=null)
    {
        view??=visible;
        if(!active){view.Clear();return Protocol.Error("inactive");}
        var fields=command.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        long? fromEpoch=null;int? fromTick=null;
        if(fields.Length!=1)
        {
            if(fields.Length!=3 || !long.TryParse(fields[1],System.Globalization.NumberStyles.None,System.Globalization.CultureInfo.InvariantCulture,out var e) ||
                !int.TryParse(fields[2],System.Globalization.NumberStyles.None,System.Globalization.CultureInfo.InvariantCulture,out var t))
                return Protocol.Error("invalid-frame-cursor");
            fromEpoch=e;fromTick=t;
        }
        bool drops=fields[0].EndsWith("-drops",StringComparison.Ordinal);
        if(drops)fields[0]=fields[0][..^6];
        bool gridCenters=fields[0].EndsWith("-gc",StringComparison.Ordinal);
        string frameVerb=gridCenters?fields[0][..^3]:fields[0];
        bool plantGeometry=frameVerb.EndsWith("-pg",StringComparison.Ordinal);
        string baseVerb=plantGeometry?frameVerb[..^3]:frameVerb;
        bool cobCooldown=baseVerb.EndsWith("-cobs",StringComparison.Ordinal);
        string verb=cobCooldown?baseVerb[..^5]:baseVerb;
        Func<object> rejectFactory=verb is "frame-reject" or "frame-public" or "frame-reject-hp" or "frame-public-hp"?()=>PlantReject.Capture(app):null;
#if PVZ_AVZ_PRIVATE_COMPAT
        if(rejectFactory!=null&&(ReferenceEquals(view,privateFogFrame)||ReferenceEquals(view,strictFreshLegalityFrame)))
            rejectFactory=()=>PlantReject.CapturePrivateFogless(app);
#endif
        return view.Read(app,protocol.Epoch,tick,app.mBoard.mCurrentWave,waves.Anchor,fromEpoch,fromTick,leadOverride??waves.Lead,includeGrid:verb is "frame-grid" or "frame-public" or "frame-grid-hp" or "frame-public-hp",rejectFactory:rejectFactory,includeHealth:verb is "frame-hp" or "frame-grid-hp" or "frame-reject-hp" or "frame-public-hp",includeCobCooldown:cobCooldown,includePlantGeometry:plantGeometry,includeGridCenters:gridCenters,dropsFactory:drops?()=>VisibleOrdinaryDrops(app):null);
    }

    // Evaluate fog only on collection scans. An invisible candidate must not
    // win selection, leak its ID through a failed receipt, or starve a visible one.
    private static Func<Coin,bool> DropVisibility(LawnApp app,Board b)
    {
        if(app.IsStormyNightLevel()||app.mGameMode==GameMode.ChallengeInvisighoul)return _=>false;
        if(!b.StageHasFog())return null;
        var columns=OrdinaryGridVisibility.CaptureColumns(app,b);
        return c=>ClearDrop(b,c,columns);
    }

    private static bool ClearDrop(Board b,Coin c,bool[] clear)
    {
        if(!b.StageHasFog())return true;
        for(int col=0;col<clear.Length;col++){
            int left=b.GridToPixelX(col,0),right=left+Constants.New.Board_GridCellSizeX;
            if(c.mPosX>=left && c.mPosX+c.mWidth<=right)return clear[col];
        }
        return false;
    }

    private static object VisibleOrdinaryDrops(LawnApp app)
    {
        var b=app.mBoard;
        if(b.mCoins.Count>4096||app.IsStormyNightLevel()||app.mGameMode==GameMode.ChallengeInvisighoul)
            return new {available=false,rows=Array.Empty<object>()};
        var clear=b.StageHasFog()?OrdinaryGridVisibility.CaptureColumns(app,b):null;
        var rows=b.mCoins.Where(c=>LiveBridge.CoinVisible(b,c)&&LiveOrdinaryDrop(c)&&ClearDrop(b,c,clear))
            .Take(257).Select(c=>new {id=c.ControlId,type=AutoCollect.OriginalType(c.mType),x=c.mPosX,y=c.mPosY}).ToArray();
        return new {available=rows.Length<=256,rows=rows.Length<=256?rows:rows[..0]};
    }

    internal static string Shovel(LawnApp app,int[] args,bool requireCob=false)
    {
        if(!Active(app))return "inactive";
        var b=app.mBoard;int row=args[0]-1,col=args[1]-1;
        if(row<0||row>=(b.StageHas6Rows()?6:5)||col<0||col>=Constants.GRIDSIZEX)return "outside-board";
        if(b.mCursorObject.mCursorType!=CursorType.Normal)return "cursor-busy";
        string pickup=Dispatch(app,new Protocol.Input("shovel",0,0));
        if(pickup!="dispatched")return pickup;
        if(b.mCursorObject.mCursorType!=CursorType.Shovel)return "shovel-not-picked";
        b.MachineShovelPassthrough=true;
        try
        {
            int x=(int)((b.GridToPixelX(col,row)+40)*Constants.S),y=(int)((b.GridToPixelY(col,row)+40)*Constants.S);
            Plant Hit(int px,int py)
            {
                var hit=b.ToolHitTest(px,py,false);
                return hit.mObjectType==GameObjectType.Plant&&hit.mObject is Plant p&&!p.mDead&&p.mVisible&&
                    p.mPlantCol==col&&p.mRow==row?p:null;
            }
            var p=Hit(x,y);
            // A pumpkin ring is an ordinary click target outside the center.
            // Explicit pumpkin-only shovel may seek a bounded nearby point,
            // but only when it resolves to the requested current same-cell
            // plant through the native ToolHitTest. No direct Die() call.
            bool ring=false;
            if(args.Length>=3&&args[2]==(int)SeedType.Pumpkinshell&&p?.mSeedType!=SeedType.Pumpkinshell)
            {
                var center=b.GetAbsPos();var wm=b.mWidgetManager;
                foreach(var offset in new[]{(0,32),(32,0),(-32,0),(24,24),(-24,24),(0,38),(36,12),(-36,12)})
                {
                    int px=(int)((b.GridToPixelX(col,row)+40+offset.Item1)*Constants.S);
                    int py=(int)((b.GridToPixelY(col,row)+40+offset.Item2)*Constants.S);
                    if(wm.GetWidgetAt((int)center.x+px,(int)center.y+py)!=b)continue;
                    var candidate=Hit(px,py);
                    if(candidate?.mSeedType!=SeedType.Pumpkinshell)continue;
                    p=candidate;x=px;y=py;ring=true;break;
                }
            }
            if(p==null)return "no-target-plant";
            if(args.Length>=3 && (int)p.mSeedType!=args[2])return "wrong-target-plant";
            if(args.Length==4)
            {
                if(p.ControlId!=args[3])return requireCob?"cob-replaced":"plant-replaced";
                // Plant.UpdateShooting releases the actual projectile when
                // the firing counter reaches 1. Preserve managed-cannon guard;
                // ordinary priority shovel still uses the actual UI click.
                if(requireCob&&(p.mSeedType!=SeedType.Cobcannon||p.NotOnGround()||
                   p.mState==PlantState.CobcannonFiring&&p.mShootingCounter>1))
                    return "cob-not-released";
            }
            int count=b.mPlantsShoveled;
            if(ring)
            {
                var wm=b.mWidgetManager;var pos=b.GetAbsPos();int ax=(int)pos.x+x,ay=(int)pos.y+y;
                if(wm.GetWidgetAt(ax,ay)!=b||wm.mActualDownButtons!=0||wm.mDownButtons!=0||wm.mLastDownWidget!=null)
                    return "occluded";
                wm.MouseMove(ax,ay);b.mMenuButton.Update();b.mStoreButton?.Update();
                if(b.mCursorObject.mCursorType!=CursorType.Shovel||!ReferenceEquals(Hit(x,y),p))return "wrong-target-plant";
                wm.MouseDown(ax,ay,1);wm.MouseUp(ax,ay,1);
            }
            else
            {
                var res=Dispatch(app,new Protocol.Input("cell",row+1,col+1),p);
                if(res!="dispatched")return res;
            }
            return b.mPlantsShoveled==count+1 && (p.mDead||!b.mPlants.Contains(p))?"shoveled":"shovel-unconfirmed";
        }
        finally {b.MachineShovelPassthrough=false;if(b.mCursorObject.mCursorType==CursorType.Shovel)b.ClearCursor();}
    }

    private static object Snapshot(LawnApp app, int page, bool all=false)
    {
        Board b = app.mBoard;
        if (b?.mSeedBank == null || app.mGameScene != GameScenes.Playing)
            return new { scene = app.mGameScene.ToString(), mode = app.mGameMode.ToString() };
        int size = all ? int.MaxValue : 64;
        // No enemy radar in obscured modes (even where part of a fog board is visible).
        bool hideEnemies = b.StageHasFog() || app.IsStormyNightLevel() || app.mGameMode == GameMode.ChallengeInvisighoul;
        var enemies = hideEnemies ? Array.Empty<object>() : b.mZombies.Skip(page * size).Take(size)
            .Where(z => !z.mDead && z.mVisible && z.mPosX >= 0 && z.mPosX < 800)
            .Select(z => (object)new { id = z.ControlId, type = z.mZombieType.ToString(), row = z.mRow+1,
                x = z.mPosX, y = z.mPosY, hp = z.mBodyHealth }).ToArray();
        return new {
            scene = app.mGameScene.ToString(), mode = app.mGameMode.ToString(), level = b.mLevel,
            rows = b.StageHas6Rows() ? 6 : 5, cols = Constants.GRIDSIZEX, sun = b.mSunMoney,
            wavesSpawned = b.mCurrentWave, totalWaves = b.mNumWaves, paused = b.mPaused,
            cursor = b.mCursorObject?.mCursorType.ToString(), shovel = b.mShowShovel, page,
            more = (long)(page + 1) * size < Math.Max(b.mPlants.Count, Math.Max(b.mCoins.Count, hideEnemies ? 0 : b.mZombies.Count)),
            seeds = b.mSeedBank.mSeedPackets.Take(b.mSeedBank.mNumPackets).Select((p,i) =>
                new { slot = i+1, type = p.mPacketType.ToString(), imitates = p.mImitaterType.ToString(),
                    ready = p.CanPickUp(), cooldown = p.mRefreshing ? Math.Max(0,p.mRefreshTime-p.mRefreshCounter) : 0 }).ToArray(),
            plants = b.mPlants.Skip(page*size).Take(size).Where(p => !p.mDead && p.mVisible).Select(p =>
                all ? (object)new { id=p.ControlId,type=p.mSeedType.ToString(),row=p.mRow+1,col=p.mPlantCol+1,
                    hp=p.mPlantHealth,phase=p.mState.ToString(),asleep=p.mIsAsleep,imitates=p.mImitaterType.ToString(),wakeCountdown=p.mWakeUpCounter }
                : new { id = p.ControlId, type = p.mSeedType.ToString(), row = p.mRow+1, col = p.mPlantCol+1,
                    hp = p.mPlantHealth, phase = p.mState.ToString() }).ToArray(),
            enemiesHidden = hideEnemies, zombies = enemies,
            coins = b.mCoins.Skip(page*size).Take(size).Where(c => !c.mDead && c.mVisible && !c.mIsBeingCollected)
                .Select(c => new { id = c.ControlId, type = c.mType.ToString(), x = c.mPosX, y = c.mPosY }).ToArray()
        };
    }

    private static int PlantSlot(Board b,int seed)
    {
        for(int i=0;i<b.mSeedBank.mNumPackets;i++)
        {
            var p=b.mSeedBank.mSeedPackets[i];
            int kind=p.mPacketType==SeedType.Imitater ? 48+(int)p.mImitaterType : (int)p.mPacketType;
            if(seed==101+i || kind==seed)return i;
        }
        return -1;
    }

    private static string PlantAny(LawnApp app,int[] candidates)
    {
        if(!Active(app))return "inactive";
        var b=app.mBoard;int rows=b.StageHas6Rows()?6:5;
        if(!CardAlternatives.Valid(candidates,rows))return "outside-board";
        if(b.mCursorObject.mCursorType!=CursorType.Normal)return "cursor-busy";
        int slot=PlantSlot(b,candidates[0]);
        if(slot<0)return "card-not-selected";
        var packet=b.mSeedBank.mSeedPackets[slot];
        if(!packet.CanPickUp())return "seed-not-ready";
        var type=packet.mPacketType==SeedType.Imitater?packet.mImitaterType:packet.mPacketType;
        // The existing public, conservative rule projection is evaluated only
        // for the actual selected base card. Illegal prefix cells never receive
        // mouse input. The decisive cell is revalidated and planted by exactly
        // the ordinary native action, on this game-thread callback.
        var selected=CardAlternatives.Choose(PlantReject.Capture(app,(int)type),(int)type,candidates,rows);
        return selected.Error??Plant(app,new WaveControl.Card(candidates[0],selected.Row,selected.Col));
    }

    // Ordinary coffee targeted at the exact currently observed sleeping
    // plant; never wake a replacement plant due to stale host observation.
    private static string CoffeeIdentity(LawnApp app,int[] n)
    {
        if(!Active(app))return "inactive";
        Board b=app.mBoard;int row=n[0]-1,col=n[1]-1;
        if(row<0||row>=(b.StageHas6Rows()?6:5)||col<0||col>=Constants.GRIDSIZEX)return "outside-board";
        if(!OrdinaryGridVisibility.EntireCellVisible(OrdinaryGridVisibility.CaptureColumns(app,b),row,col,b.StageHas6Rows()?6:5))
            return "coffee-target-occluded";
        PlantsOnLawn at=default;b.GetPlantsOnLawn(col,row,ref at);
        if(at.mNormalPlant is not Plant p||p.mDead||!p.mVisible||p.mSquished||p.ControlId!=n[3]||(int)p.mSeedType!=n[2])return "coffee-replaced";
        if(!p.mIsAsleep||p.mWakeUpCounter!=0||p.mOnBungeeState!=PlantOnBungeeState.NotOnBungee||at.mFlyingPlant!=null)return "coffee-not-asleep";
        return Plant(app,new WaveControl.Card((int)SeedType.InstantCoffee,row+1,col+1));
    }

    // Same ordinary exact click, with a bounded pre/post identity proof.
    // It is not returned as success until the normal independent ACK and
    // the current public frame also agree. No identity for consumed/ambiguous plants.
    private static string PlantWithProof(LawnApp app,WaveControl.Card req,out int? id,bool wantView,out object view)
    {
        id=null;view=null;var b=app.mBoard;
        if(b==null||b.mPlants.Count>VisibleFrame.ScanBudget)return Plant(app,req);
        int slot=PlantSlot(b,req.Seed);
        if(slot<0)return Plant(app,req);
        var packet=b.mSeedBank.mSeedPackets[slot];
        var expected=packet.mPacketType;
        int rows=b.StageHas6Rows()?6:5;
        bool Match(Plant p)=>VisibleFrame.VisiblePlant(p,rows)&&p.mRow==req.Row-1&&p.mPlantCol==req.Col-1&&p.mSeedType==expected;
        var before=b.mPlants.Where(Match).Select(p=>p.ControlId).ToHashSet();
        string result=Plant(app,req);
        if(result!="planted"||!ReferenceEquals(b,app.mBoard)||b.mPlants.Count>VisibleFrame.ScanBudget)return result;
        var fresh=b.mPlants.Where(p=>Match(p)&&!before.Contains(p.ControlId)).Take(2).ToArray();
        if(fresh.Length==1){
            var p=fresh[0];id=p.ControlId;
            if(wantView){
                var columns=OrdinaryGridVisibility.CaptureColumns(app,b);
                bool clear(int c)=>OrdinaryGridVisibility.EntireCellVisible(columns,p.mRow,c,rows);
                if(clear(p.mPlantCol)&&(p.mSeedType!=SeedType.Cobcannon||clear(p.mPlantCol+1)))
                    view=new {id=p.ControlId,type=(int)p.mSeedType,row=p.mRow+1,col=p.mPlantCol+1,hp=p.mPlantHealth,asleep=p.mIsAsleep};
            }
        }
        return result;
    }

    internal static string Plant(LawnApp app, WaveControl.Card req)
    {
        if (!Active(app)) return "inactive";
        var b=app.mBoard;
        if(req.Row>(b.StageHas6Rows()?6:5) || req.Col>Constants.GRIDSIZEX) return "outside-board";
        if(b.mCursorObject.mCursorType!=CursorType.Normal) return "cursor-busy";
        int slot=PlantSlot(b,req.Seed);
        if(slot<0) return "card-not-selected";
        var packet=b.mSeedBank.mSeedPackets[slot];
        if(!packet.CanPickUp()) return "seed-not-ready";
        var type=packet.mPacketType==SeedType.Imitater?packet.mImitaterType:packet.mPacketType;
        var reason=b.CanPlantAt(req.Col-1,req.Row-1,type);
        if(reason!=PlantingReason.Ok) return "illegal-cell:"+reason;
        string selected=Dispatch(app,new Protocol.Input("seed",slot+1,0));
        if(selected!="dispatched") return selected;
        if(!b.IsPlantInCursor()) return "selection-rejected";
        int uses=packet.mTimesUsed;
#if PVZ_AVZ_PRIVATE_COMPAT
        var bridge=Instance;
        bool freshProof=bridge!=null&&req.Seed is 14 or 15&&packet.mPacketType!=SeedType.Imitater&&
            b.mPlants.Count<=VisibleFrame.ScanBudget&&bridge.MayObserveFreshAsh(app)&&
            !b.mPlants.Any(p=>!p.mDead&&!p.mSquished&&p.mRow==req.Row-1&&p.mPlantCol==req.Col-1&&(int)p.mSeedType==req.Seed);
        HashSet<int> before=freshProof?b.mPlants.Select(p=>p.ControlId).ToHashSet():null;
#endif
        string placed=Dispatch(app,new Protocol.Input("cell",req.Row,req.Col));
        if(b.IsPlantInCursor()) b.RefreshSeedPacketFromCursor(); // undo only this command's pickup
        // Conveyor replenishment is not an ordinary packet-use receipt.
        if(placed!="dispatched") return placed;
#if PVZ_AVZ_PRIVATE_COMPAT
        if(freshProof&&packet.mTimesUsed>uses&&bridge.MayObserveFreshAsh(app)){
            var added=b.mPlants.Where(p=>!p.mDead&&!p.mSquished&&p.mPlantHealth>0&&!p.mIsAsleep&&
                p.mRow==req.Row-1&&p.mPlantCol==req.Col-1&&(int)p.mSeedType==req.Seed&&!before.Contains(p.ControlId)).Take(2).ToArray();
            if(added.Length==1)bridge.KeepFreshAsh(app,new FreshAshCard(req.Seed,req.Row,req.Col,added[0].ControlId,b.mMainCounter,bridge.protocol.Epoch));
        }
#endif
        return packet.mTimesUsed>uses ? "planted" : "dispatched-unconfirmed";
    }

    // Explicit QA-local observation only; never synthesize hardware releases or clear widget state.
    private static readonly bool InputDiag = Environment.GetEnvironmentVariable("PVZ_R4_INPUT_DIAG")=="1";
    private static (int actual,int down,object widget,bool focus,int left,int right,int middle)? r4Last;
    private static void InputTrace(LawnApp app,string phase,int tick,bool force=false){
        if(!InputDiag||app?.mWidgetManager==null)return;
        var w=app.mWidgetManager;
        var m=Instance is {backgroundMode:true,desktopUnfocused:true}?default:Microsoft.Xna.Framework.Input.Mouse.GetState();
        var key=(w.mActualDownButtons,w.mDownButtons,(object)w.mLastDownWidget,w.mHasFocus,(int)m.LeftButton,(int)m.RightButton,(int)m.MiddleButton);
        if(!force&&r4Last.HasValue&&r4Last.Value.Equals(key))return;
        r4Last=key;
        Console.WriteLine($"PVZ_R4_INPUT phase={phase} tick={tick} actual={w.mActualDownButtons} down={w.mDownButtons} widget={w.mLastDownWidget?.GetType().Name??"none"} focus={w.mHasFocus} left={m.LeftButton} right={m.RightButton} middle={m.MiddleButton}");
    }
    private static readonly bool TraceOcclusion = Environment.GetEnvironmentVariable("PVZ_R4_HIT_DIAG")=="1";
    private static string Dispatch(LawnApp app, Protocol.Input a, Plant verifiedShovel=null)
    {
        if (!Active(app)) return "inactive";
        Board b = app.mBoard;
        var wm = app.mWidgetManager;
        if (wm.mActualDownButtons != 0 || wm.mDownButtons != 0 || wm.mLastDownWidget != null){InputTrace(app,"refused-"+a.Verb,b.mMainCounter,true);return "user-dragging";}
        int x, y;
        SeedPacket seed = null;
        Coin coin = null;
        switch (a.Verb)
        {
            case "seed":
                if (a.A > b.mSeedBank.mNumPackets || b.mCursorObject.mCursorType != CursorType.Normal) return "slot-or-cursor";
                seed = b.mSeedBank.mSeedPackets[a.A-1];
                if (!seed.CanPickUp()) return "seed-not-ready";
                x = 1; y = seed.CenterY(); break;
            case "shovel":
                if (!b.mShowShovel || b.mCursorObject.mCursorType != CursorType.Normal) return "shovel-unavailable";
                var r = b.GetShovelButtonRect(); x = r.mX + r.mWidth/2; y = r.mY + r.mHeight/2; break;
            case "collect":
                if (b.mCursorObject.mCursorType != CursorType.Normal) return "cursor-busy";
                coin = b.mCoins.Find(c => c.ControlId == a.A && !c.mDead && c.mVisible && !c.mIsBeingCollected);
                if (coin == null) return "no-such-coin";
                x = (int)((coin.mPosX+coin.mWidth/2)*Constants.S);
                y = (int)((coin.mPosY+coin.mHeight/2)*Constants.S); break;
            case "cell":
                if (a.A > (b.StageHas6Rows() ? 6 : 5) || a.B > Constants.GRIDSIZEX) return "outside-board";
                int col = a.B-1, row = a.A-1;
                int px = b.GridToPixelX(col,row)+40, py = b.GridToPixelY(col,row)+40;
                // Use precisely the ordinary planting projection, including special seed offsets.
                if (b.IsPlantInCursor() &&
                    (b.PlantingPixelToGridX(px,py,b.GetSeedTypeInCursor()) != col ||
                     b.PlantingPixelToGridY(px,py,b.GetSeedTypeInCursor()) != row)) return "ambiguous-cell";
                x = (int)(px*Constants.S); y = (int)(py*Constants.S); break;
            default: return "unsupported";
        }
        var pos = b.GetAbsPos();
        int ax = (int)pos.x + x, ay = (int)pos.y + y;
        var widget=wm.GetWidgetAt(ax,ay);
        if (widget != b) {
            if(TraceOcclusion)Console.WriteLine($"PVZ_R4_HIT blocked=widget tick={b.mMainCounter} verb={a.Verb} a={a.A} b={a.B} x={x} y={y} cursor={b.mCursorObject.mCursorType} widget={widget?.GetType().Name}");
            return "occluded";
        }
        wm.MouseMove(ax,ay);
        b.mMenuButton.Update(); b.mStoreButton?.Update();
        b.MouseHitTest(x,y,out var hit,false);
        // Desktop Board.MouseDownInternal deliberately does not collect a hit coin while holding a bank plant.
        // It invokes MouseUpWithPlant and rechecks native CanPlantAt, packet cost/cooldown and position.
        // Whitelist only that precise desktop case: all modal/widget/drag/seed-slot checks remain real.
        bool bankPlantOverCoin=a.Verb=="cell" && b.mCursorObject.mCursorType==CursorType.PlantFromBank &&
            hit.mObjectType==GameObjectType.Coin && hit.mObject is Coin bankDrop && CobControl.PassiveDropAt(b,bankDrop,x,y);
        bool shovelOverCoin=a.Verb=="cell" && verifiedShovel!=null &&
            b.mCursorObject.mCursorType==CursorType.Shovel &&
            hit.mObjectType==GameObjectType.Coin && hit.mObject is Coin shovelDrop &&
            CobControl.PassiveDropAt(b,shovelDrop,x,y) &&
            ReferenceEquals(b.ToolHitTest(x,y,false).mObject,verifiedShovel);
        bool blocked=(seed != null && hit.mObject != seed) || (coin != null && hit.mObject != coin) ||
            (a.Verb == "shovel" && hit.mObjectType != GameObjectType.Shovel) ||
            (a.Verb == "cell" && hit.mObjectType != GameObjectType.None && hit.mObjectType != GameObjectType.Plant && !bankPlantOverCoin && !shovelOverCoin);
        if(TraceOcclusion && (blocked||bankPlantOverCoin||shovelOverCoin))
            Console.WriteLine($"PVZ_R4_HIT blocked={blocked} tick={b.mMainCounter} verb={a.Verb} a={a.A} b={a.B} x={x} y={y} cursor={b.mCursorObject.mCursorType} hit={hit.mObjectType} dropId={(hit.mObject is Coin drop?drop.ControlId:-1)}");
        if(blocked)return "occluded";
        wm.MouseDown(ax,ay,1);
        wm.MouseUp(ax,ay,1);
        if(InputDiag)InputTrace(app,"after-"+a.Verb,b.mMainCounter);
        return "dispatched"; // a click, not a guarantee that the game accepted the action
    }
}
#endif
