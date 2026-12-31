#if PVZ_MACHINE_CONTROL
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json.Serialization;
using Sexy;

namespace Lawn.MachineControl;

// Demand-only ordinary player-facing telemetry. Run only on the game thread.
// It never discovers hidden/night-fog enemies or reads process memory. At most
// two immutable samples survive; no scan occurs when no controller requests one.
internal sealed class VisibleFrame
{
    internal const int MaxPlants=256, MaxZombies=256, MaxSeeds=10, MaxPlaceItems=108, ScanBudget=4096;

    // Legacy ready is the ordinary clickable state, not native mActive.
    // Nullable raw counters are observations of fixed-deck seed packets only.
    internal sealed record Seed(int slot,int type,bool ready,int cooldown,bool? active,int? initialCd,int? elapsedCd,int? cost,[property: JsonIgnore(Condition=JsonIgnoreCondition.WhenWritingNull)] int? baseRecharge=null);
    internal sealed record PlantRow(int id,int type,int row,int col,int hp,bool asleep,int imitates,int? maxHp,bool? cobReady,int? cobCooldown,PlantGeometry geometry=null,PlantPosition position=null,[property: JsonIgnore(Condition=JsonIgnoreCondition.WhenWritingNull)] int? cobState=null,[property: JsonIgnore(Condition=JsonIgnoreCondition.WhenWritingNull)] int? cobStateCountdown=null);
    internal sealed record PlantGeometry(int effectiveDefenseLeft,int effectiveDefenseWidth);
    internal sealed record PlantPosition(int x,int y);
    internal sealed record GridCenter(int row,int col,int? x,int? y);
    internal sealed record ZombieRow(int id,int type,int row,float x,int hp,
        int? existTime,int? slowCountdown,int? freezeCountdown,int? fixationCountdown,
        float ordinate,int? state,int? stateCountdown,float? circulationRate,ZombieGeometry geometry,int? oneHp,int? twoHp);
    internal sealed record ZombieGeometry(int attackAbscissa,int attackWidth,int bulletAbscissa,int hurtWidth,
        int effectiveAttackLeft,int effectiveAttackWidth,int effectiveHurtLeft,int effectiveHurtWidth);
    // Synthetic per-cell/type key only; not native object identity. A crater's
    // remaining lifetime is ordinary placement-blocking information.
    internal sealed record PlaceItemRow(int id,int type,int row,int col,int? value);
    private sealed record Frame(long Epoch,int Tick,int Wave,int? WaveStart,int? Lead,bool Available,bool Active,
        int Sun,string Mode,int ModeId,int Scene,int Rows,int Cols,bool Hidden,Seed[] Seeds,PlantRow[] Plants,ZombieRow[] Zombies,
        bool SeedsCut,bool PlantsCut,bool ZombiesCut,PlaceItemRow[] PlaceItems,bool PlaceItemsCut,GridCenter[] Centers=null)
    {
        public bool Complete => Available && Active && !SeedsCut && !PlantsCut && !ZombiesCut;
    }
#if PVZ_AVZ_PRIVATE_COMPAT
    private readonly bool privateFoglessView;
    internal VisibleFrame(bool privateFoglessView=false){this.privateFoglessView=privateFoglessView;}
#endif
    private Frame current,previous;
    private Board identity;
    private bool gridRequested,rejectRequested,healthRequested,cobCooldownRequested,plantGeometryRequested,gridCentersRequested;
    private object plantReject;
    private GridCooldownProjection.Table gridCooldown;
    internal int Captures {get;private set;} // used by tests, not an externally writable metric
    internal void Clear(){current=null;previous=null;identity=null;gridCooldown=null;gridRequested=false;rejectRequested=false;healthRequested=false;cobCooldownRequested=false;plantGeometryRequested=false;gridCentersRequested=false;plantReject=null;}

    private static bool InRows(int row,int rows)=>row>=0&&row<rows;
    internal static bool VisiblePlant(Plant p,int rows)=>p!=null&&!p.mDead&&!p.mSquished&&p.mVisible&&
        p.mPlantHealth>0&&p.mOnBungeeState!=PlantOnBungeeState.RisingWithBungee&&
        InRows(p.mRow,rows)&&p.mPlantCol>=0&&p.mPlantCol<Constants.GRIDSIZEX;

    // A deliberately conservative boundary: nothing offscreen, hidden by fog,
    // underground/in the water, suspended by a bungee or entering as a cutscene
    // entity. The ordinary view position is not a future movement predictor.
    private static bool VisibleZombie(Zombie z,int rows)=>z!=null&&z.mVisible&&!z.IsDeadOrDying()&&
        z.mBodyHealth>0&&z.IsOnBoard()&&(int)z.mZombieType>=0&&
        InRows(z.mRow,rows)&&float.IsFinite(z.mPosX)&&z.mPosX>=0&&z.mPosX<800&&
        float.IsFinite(z.mPosY)&&z.mPosY>=0&&z.mPosY<600&&
        z.mZombieType!=ZombieType.Bungee&&z.mZombieType!=ZombieType.Boss&&
        z.mZombieHeight!=ZombieHeight.DraggedUnder&&z.mZombieHeight!=ZombieHeight.GettingBungeeDropped&&
        z.mZombiePhase!=ZombiePhase.DiggerTunneling&&z.mZombiePhase!=ZombiePhase.DiggerTunnelingPauseWithoutAxe&&
        z.mZombiePhase!=ZombiePhase.DiggerRising&&z.mZombiePhase!=ZombiePhase.DiggerRiseWithoutAxe&&
        z.mZombiePhase!=ZombiePhase.SnorkelWalkingInPool&&z.mZombiePhase!=ZombiePhase.SnorkelIntoPool&&
        z.mZombiePhase!=ZombiePhase.SnorkelDownFromEat&&z.mZombiePhase!=ZombiePhase.SnorkelUpToEat&&
        z.mZombiePhase!=ZombiePhase.RisingFromGrave&&z.mZombiePhase!=ZombiePhase.DancerRising;

    private static bool Available(LawnApp app)=>app is {mGameScene:GameScenes.Playing,mBoard:{mSeedBank:not null}}&&
        !app.mEasyPlantingCheat&&(app.IsAdventureMode()||app.IsQuickPlayMode()||app.IsSurvivalMode());
    private static bool Active(LawnApp app)=>Available(app)&&!app.mBoard.mPaused&&app.mBoard.mTimeStopCounter==0&&
        app.mBoard.CanInteractWithBoardButtons()&&!app.mBoard.HasLevelAwardDropped();

    private bool HideEnemies(LawnApp app)=>!Active(app)||(app.mBoard.StageHasFog()
#if PVZ_AVZ_PRIVATE_COMPAT
        &&!(privateFoglessView&&GameBridge.PrivateScopedFlag(app.mBoard,2))
#endif
        )||app.IsStormyNightLevel()||app.mGameMode==GameMode.ChallengeInvisighoul;
    private bool[] VisibleColumns(LawnApp app,Board board)
    {
#if PVZ_AVZ_PRIVATE_COMPAT
        if(privateFoglessView&&GameBridge.PrivateScopedFlag(board,2))return Enumerable.Repeat(true,Constants.GRIDSIZEX).ToArray();
#endif
        return OrdinaryGridVisibility.CaptureColumns(app,board);
    }

    private static int OriginalScene(BackgroundType t)=>t switch
    {
        BackgroundType.Num1Day=>0,BackgroundType.Num2Night=>1,
        BackgroundType.Num3Pool=>2,BackgroundType.Num4Fog=>3,
        BackgroundType.Num5Roof=>4,BackgroundType.Num6Boss=>5,_=>-1
    };

    private static int? NonnegativeTimer(int value)=>value>=0?value:null;
    // Source-derived mapping from historical original phase names/codes,
    // not the managed enum's underlying ordinal. Unknown/new phases fail closed.
    private static int? OriginalZombieState(ZombiePhase phase)=>phase switch
    {
        ZombiePhase.ZombieNormal=>0,
        ZombiePhase.ZombieDying=>1,
        ZombiePhase.ZombieBurned=>2,
        ZombiePhase.ZombieMowered=>3,
        ZombiePhase.BungeeDiving=>4,
        ZombiePhase.BungeeDivingScreaming=>5,
        ZombiePhase.BungeeAtBottom=>6,
        ZombiePhase.BungeeGrabbing=>7,
        ZombiePhase.BungeeRising=>8,
        ZombiePhase.BungeeHitOuchy=>9,
        ZombiePhase.BungeeCutscene=>10,
        ZombiePhase.PolevaulterPreVault=>11,
        ZombiePhase.PolevaulterInVault=>12,
        ZombiePhase.PolevaulterPostVault=>13,
        ZombiePhase.RisingFromGrave=>14,
        ZombiePhase.JackInTheBoxRunning=>15,
        ZombiePhase.JackInTheBoxPopping=>16,
        ZombiePhase.BobsledSliding=>17,
        ZombiePhase.BobsledBoarding=>18,
        ZombiePhase.BobsledCrashing=>19,
        ZombiePhase.PogoBouncing=>20,
        ZombiePhase.PogoHighBounce1=>21,
        ZombiePhase.PogoHighBounce2=>22,
        ZombiePhase.PogoHighBounce3=>23,
        ZombiePhase.PogoHighBounce4=>24,
        ZombiePhase.PogoHighBounce5=>25,
        ZombiePhase.PogoHighBounce6=>26,
        ZombiePhase.PogoForwardBounce2=>27,
        ZombiePhase.PogoForwardBounce7=>28,
        ZombiePhase.NewspaperReading=>29,
        ZombiePhase.NewspaperMaddening=>30,
        ZombiePhase.NewspaperMad=>31,
        ZombiePhase.DiggerTunneling=>32,
        ZombiePhase.DiggerRising=>33,
        ZombiePhase.DiggerTunnelingPauseWithoutAxe=>34,
        ZombiePhase.DiggerRiseWithoutAxe=>35,
        ZombiePhase.DiggerStunned=>36,
        ZombiePhase.DiggerWalking=>37,
        ZombiePhase.DiggerWalkingWithoutAxe=>38,
        ZombiePhase.DiggerCutscene=>39,
        ZombiePhase.DancerDancingIn=>40,
        ZombiePhase.DancerSnappingFingers=>41,
        ZombiePhase.DancerSnappingFingersWithLight=>42,
        ZombiePhase.DancerSnappingFingersHold=>43,
        ZombiePhase.DancerDancingLeft=>44,
        ZombiePhase.DancerWalkToRaise=>45,
        ZombiePhase.DancerRaiseLeft1=>46,
        ZombiePhase.DancerRaiseRight1=>47,
        ZombiePhase.DancerRaiseLeft2=>48,
        ZombiePhase.DancerRaiseRight2=>49,
        ZombiePhase.DancerRising=>50,
        ZombiePhase.DolphinWalking=>51,
        ZombiePhase.DolphinIntoPool=>52,
        ZombiePhase.DolphinRiding=>53,
        ZombiePhase.DolphinInJump=>54,
        ZombiePhase.DolphinWalkingInPool=>55,
        ZombiePhase.DolphinWalkingWithoutDolphin=>56,
        ZombiePhase.SnorkelWalking=>57,
        ZombiePhase.SnorkelIntoPool=>58,
        ZombiePhase.SnorkelWalkingInPool=>59,
        ZombiePhase.SnorkelUpToEat=>60,
        ZombiePhase.SnorkelEatingInPool=>61,
        ZombiePhase.SnorkelDownFromEat=>62,
        ZombiePhase.ZombiquariumAccel=>63,
        ZombiePhase.ZombiquariumDrift=>64,
        ZombiePhase.ZombiquariumBackAndForth=>65,
        ZombiePhase.ZombiquariumBite=>66,
        ZombiePhase.CatapultLaunching=>67,
        ZombiePhase.CatapultReloading=>68,
        ZombiePhase.GargantuarThrowing=>69,
        ZombiePhase.GargantuarSmashing=>70,
        ZombiePhase.ImpGettingThrown=>71,
        ZombiePhase.ImpLanding=>72,
        ZombiePhase.BalloonFlying=>73,
        ZombiePhase.BalloonPopping=>74,
        ZombiePhase.BalloonWalking=>75,
        ZombiePhase.LadderCarrying=>76,
        ZombiePhase.LadderPlacing=>77,
        ZombiePhase.BossEnter=>78,
        ZombiePhase.BossIdle=>79,
        ZombiePhase.BossSpawning=>80,
        ZombiePhase.BossStomping=>81,
        ZombiePhase.BossBungeesEnter=>82,
        ZombiePhase.BossBungeesDrop=>83,
        ZombiePhase.BossBungeesLeave=>84,
        ZombiePhase.BossDropRv=>85,
        ZombiePhase.BossHeadEnter=>86,
        ZombiePhase.BossHeadIdleBeforeSpit=>87,
        ZombiePhase.BossHeadIdleAfterSpit=>88,
        ZombiePhase.BossHeadSpit=>89,
        ZombiePhase.BossHeadLeave=>90,
        ZombiePhase.YetiRunning=>91,
        ZombiePhase.SquashPreLaunch=>92,
        ZombiePhase.SquashRising=>93,
        ZombiePhase.SquashFalling=>94,
        ZombiePhase.SquashDoneFalling=>95,
        _=>null
    };

    // Only the already visible jack opening cue exposes its remaining ordinary
    // 110-tick countdown. Do NOT reveal a running jack's hidden random timer,
    // or infer a timer for a phase controlled by animation rather than countdown.
    private static int? VisibleStateCountdown(Zombie z)=>
        z.mZombiePhase==ZombiePhase.JackInTheBoxPopping&&z.mPhaseCounter is >=0 and <=110?z.mPhaseCounter:null;

    // Read the actual live normalized body animation rate only for established
    // visible attack cues; no raw animation IDs, futures, or fallback value.
    private static float? VisibleAnimationRate(Zombie z)
    {
        if(z.mZombiePhase!=ZombiePhase.GargantuarSmashing&&z.mZombiePhase!=ZombiePhase.JackInTheBoxPopping)return null;
        var reanim=z.mBodyReanimID;
        return reanim is {mActive:true,mDead:false,mFrameCount:>0}&&float.IsFinite(reanim.mAnimTime)&&
            reanim.mAnimTime>=0&&reanim.mAnimTime<=1?reanim.mAnimTime:null;
    }
    private static ZombieGeometry ObserveGeometry(Zombie z)
    {
        var (attackLeft,attackWidth,hurtLeft,hurtWidth)=z.ObserveHorizontalCollision();
        var a=z.mZombieAttackRect;var h=z.mZombieRect;
        static bool Offset(int v)=>v>=-4096&&v<=4096;
        static bool Width(int v)=>v>=0&&v<=4096;
        if(!Offset(a.mX)||!Offset(h.mX)||!Offset(attackLeft)||!Offset(hurtLeft)||
           !Width(a.mWidth)||!Width(h.mWidth)||!Width(attackWidth)||!Width(hurtWidth))return null;
        return new(a.mX,a.mWidth,h.mX,h.mWidth,attackLeft,attackWidth,hurtLeft,hurtWidth);
    }
#if PVZ_AVZ_PRIVATE_COMPAT
    // Separate explicitly authorized offline compatibility observer. In
    // particular, a running jack's real phase counter and off-screen rows
    // are intentionally NOT added to the ordinary visibility projection.
    internal static object ObservePrivateZombieDetail(Zombie z)
    {
        var anim=z.mBodyReanimID;
        float? rate=anim is {mActive:true,mDead:false,mFrameCount:>0}&&float.IsFinite(anim.mAnimTime)&&
            anim.mAnimTime>=0&&anim.mAnimTime<=1?anim.mAnimTime:null;
        return new {state=OriginalZombieState(z.mZombiePhase),countdown=NonnegativeTimer(z.mPhaseCounter),
            slow=NonnegativeTimer(z.mChilledCounter),freeze=NonnegativeTimer(z.mIceTrapCounter),
            fixation=NonnegativeTimer(z.mButteredCounter),y=float.IsFinite(z.mPosY)?(float?)z.mPosY:null,
            rate,geometry=ObserveGeometry(z)};
    }
#endif
    // Read live, visible values from the native objects, not nominal type stats.
    // An absent part may have a stale nonzero field after a forced detach;
    // that inconsistency is unknown rather than reporting invisible armor.
    private static int? PartHealth(bool present,int hp,int maxHp)=>
        present?(hp>0&&hp<=maxHp?hp:null):(hp==0?0:null);
    private static int? MaxPlantHealth(Plant p,bool[] visible)=>
        visible!=null&&p.mPlantCol>=0&&p.mPlantCol<visible.Length&&visible[p.mPlantCol]&&
        p.mPlantMaxHealth>0&&p.mPlantHealth<=p.mPlantMaxHealth?p.mPlantMaxHealth:null;
    private static ZombieRow ObserveZombie(Zombie z,bool includeHealth)=>new(z.ControlId,(int)z.mZombieType,z.mRow+1,z.mPosX,z.mBodyHealth,
        NonnegativeTimer(z.mZombieAge),NonnegativeTimer(z.mChilledCounter),
        NonnegativeTimer(z.mIceTrapCounter),NonnegativeTimer(z.mButteredCounter),
        z.mPosY,OriginalZombieState(z.mZombiePhase),VisibleStateCountdown(z),VisibleAnimationRate(z),ObserveGeometry(z),
        includeHealth?PartHealth(z.mHelmType!=HelmType.None,z.mHelmHealth,z.mHelmMaxHealth):null,
        includeHealth?PartHealth(z.mShieldType!=ShieldType.None,z.mShieldHealth,z.mShieldMaxHealth):null);

    private static bool OrdinarySeed(SeedType s)=>(int)s is >=0 and <48;
    private static int SeedId(SeedPacket p)
    {
        if (p.mPacketType==SeedType.Imitater&&(int)p.mImitaterType is >=0 and <40) return 48+(int)p.mImitaterType;
        return OrdinarySeed(p.mPacketType)?(int)p.mPacketType:-1;
    }

    // Collect at most Max+1 eligible entities and inspect at most ScanBudget
    // entries. If there are more, mark the sample truncated even when the raw
    // remainder might all be hidden. Duplicate IDs are also incomplete.
    private static (TRow[] Rows,bool Cut) Limit<T,TRow>(IEnumerable<T> source,Func<T,bool> pred,
        Func<T,TRow> project,Func<TRow,int> id,int limit)
    {
        List<TRow> list=new();
        HashSet<int> ids=new();
        bool cut=false;
        int scanned=0;
        foreach(T entity in source)
        {
            if(++scanned>ScanBudget){cut=true;break;}
            if(!pred(entity))continue;
            if(list.Count>=limit){cut=true;break;}
            TRow record=project(entity);
            if(!ids.Add(id(record))){cut=true;continue;}
            list.Add(record);
        }
        list.Sort((a,b)=>id(a).CompareTo(id(b)));
        return (list.ToArray(),cut);
    }

    private static bool VisiblePlaceItem(GridItem item,int rows) =>
        item!=null&&!item.mDead&&InRows(item.mGridY,rows)&&item.mGridX>=0&&item.mGridX<Constants.GRIDSIZEX&&
        (item.mGridItemType==GridItemType.Ladder ||
         item.mGridItemType==GridItemType.Crater&&item.mGridItemCounter>0);

    private static PlantGeometry ObservePlantGeometry(Plant p,bool[] columns)
    {
        int c=p.mPlantCol;
        if(c<0||c>=columns.Length||!columns[c]||p.mSeedType==SeedType.Cobcannon&&(c+1>=columns.Length||!columns[c+1]))return null;
        // Native Plant.GetPlantRect is a pure calculation of the current
        // collision rectangle; unlike zombie GetZombieRect it has no cache write.
        var rect=p.GetPlantRect();
        return rect.mX is >=-4096 and <=4096&&rect.mWidth is >=0 and <=4096?new(rect.mX,rect.mWidth):null;
    }
    private Frame Capture(LawnApp app,long epoch,int tick,int wave,int? waveStart,int? confirmedLead,bool includeHealth,bool includeCobCooldown,bool includePlantGeometry,bool includeGridCenters)
    {
        Captures++;
        string mode=app?.mGameMode.ToString()??"Unavailable";
        int modeId=app==null?-1:(int)app.mGameMode;
        if(!Available(app))
            return new Frame(epoch,tick,wave,waveStart,confirmedLead,false,false,0,mode,modeId,-1,0,0,true,
                Array.Empty<Seed>(),Array.Empty<PlantRow>(),Array.Empty<ZombieRow>(),false,false,false,Array.Empty<PlaceItemRow>(),false);
        Board b=app.mBoard;
        int rows=b.StageHas6Rows()?6:5;
        bool active=Active(app);
        if(!active)
            return new Frame(epoch,tick,wave,waveStart,confirmedLead,true,false,0,mode,modeId,OriginalScene(b.mBackground),rows,Constants.GRIDSIZEX,true,
                Array.Empty<Seed>(),Array.Empty<PlantRow>(),Array.Empty<ZombieRow>(),false,false,false,Array.Empty<PlaceItemRow>(),false);
        bool hidden=HideEnemies(app);
        var packets=b.mSeedBank.mSeedPackets;
        int count=Math.Clamp(b.mSeedBank.mNumPackets,0,Math.Min(MaxSeeds,packets.Length));
        Seed[] seeds=new Seed[count];
        bool fixedDeck=!b.HasConveyorBeltSeedBank();
        bool seedsCut=count!=b.mSeedBank.mNumPackets||!b.mSeedBank.mVisible;
        for(int i=0;i<count;i++)
        {
            SeedPacket p=packets[i];
            if(p==null){seeds[i]=new Seed(i+1,-1,false,0,null,null,null,null);continue;}
            // Draw uses BeginDraw() for bank and packet; hidden nonempty
            // slots cannot be presented as known absence to the controller.
            if(!b.mSeedBank.mVisible||!p.mVisible)
            {
                if(p.mPacketType!=SeedType.None)seedsCut=true;
                seeds[i]=new Seed(i+1,-1,false,0,null,null,null,null);continue;
            }
            int type=SeedId(p);
            int cd=p.mRefreshing?(int)Math.Clamp((long)p.mRefreshTime-p.mRefreshCounter,0,int.MaxValue):0;
            // 241030 ASeed.IsUsable is the actual seed-active bit, not
            // CanPickUp (cost, upgrade prerequisite etc). SeedPacket.Update
            // reactivates only when elapsed > initial; CardCD's +1 is real.
            // A conveyor card can disappear/move and is not a fixed cooldown
            // slot. Fail closed on absent, unsupported or inconsistent values.
            bool known=type>=0&&fixedDeck&&p.mRefreshTime>=0&&
                p.mRefreshTime<int.MaxValue&&p.mRefreshCounter>=0&&p.mRefreshCounter<=p.mRefreshTime;
            int? cost=null,baseRecharge=null;
            // Seed-bank price is already displayed to the player, including
            // stock endless upgrade pricing. Only request this on the opted
            // in cannon/repair observation profile, never ordinary gameplay.
            if(includeCobCooldown&&type>=0&&fixedDeck)
            {
                int displayed=b.GetCurrentPlantCost(p.mPacketType,p.mImitaterType);
                if(displayed is >=0 and <=100000)cost=displayed;
                if(p.mPacketType==SeedType.Imitater?(int)p.mImitaterType is >=0 and <48:(int)p.mPacketType is >=0 and <48)
                {
                    int recharge=Plant.GetRefreshTime(p.mPacketType,p.mImitaterType);
                    if(recharge is >=0 and <=100000)baseRecharge=recharge;
                }
            }
            seeds[i]=new Seed(i+1,type,active&&type>=0&&p.CanPickUp(),cd,
                known?(bool?)p.mActive:null,known?(int?)p.mRefreshTime:null,known?(int?)p.mRefreshCounter:null,cost,baseRecharge);
        }
        bool[] healthColumns=includeHealth?VisibleColumns(app,b):null;
        // Own visible cobs only. No hidden object or future cooldown data. Fog columns use ordinary visibility.
        bool[] cobColumns=healthColumns??VisibleColumns(app,b);
        bool VisibleCob(Plant p)=>p.mSeedType==SeedType.Cobcannon && p.mPlantCol+1<cobColumns.Length&&cobColumns[p.mPlantCol]&&cobColumns[p.mPlantCol+1];
        static int? VisibleCobState(Plant p)=>p.mState switch {
            PlantState.CobcannonArming=>35, PlantState.CobcannonLoading=>36,
            PlantState.CobcannonReady=>37, PlantState.CobcannonFiring=>38,
            _=>null
        };
        var (plants,pc)=Limit(b.mPlants,p=>VisiblePlant(p,rows),p=>new PlantRow(p.ControlId,(int)p.mSeedType,
            p.mRow+1,p.mPlantCol+1,p.mPlantHealth,p.mIsAsleep,p.mSeedType==SeedType.Imitater?(int)p.mImitaterType:-1,MaxPlantHealth(p,healthColumns), VisibleCob(p) ? p.mState==PlantState.CobcannonReady&&!p.NotOnGround() : null,
            includeCobCooldown&&VisibleCob(p)?CobCooldownProjection.Observe(p):null,
            includePlantGeometry?ObservePlantGeometry(p,cobColumns):null,
            includePlantGeometry&&p.mPlantCol>=0&&p.mPlantCol<cobColumns.Length&&cobColumns[p.mPlantCol]&&
                (p.mSeedType!=SeedType.Cobcannon||p.mPlantCol+1<cobColumns.Length&&cobColumns[p.mPlantCol+1])&&
                p.mX is >=-4096 and <=4096&&p.mY is >=-4096 and <=4096?new PlantPosition(p.mX,p.mY):null,
            includeCobCooldown&&VisibleCob(p)?VisibleCobState(p):null,
            includeCobCooldown&&VisibleCob(p)&&p.mState==PlantState.CobcannonArming&&p.mStateCountdown is >=0 and <=3000?p.mStateCountdown:null),p=>p.id,MaxPlants);
        var (zombies,zc)=hidden?(Array.Empty<ZombieRow>(),false):Limit(b.mZombies,z=>VisibleZombie(z,rows),
            z=>ObserveZombie(z,includeHealth),z=>z.id,MaxZombies);
        // Same conservative obscuration gate as enemies: no global partial
        // fog table that could be mistaken for absence in unknown cells.
        var (items,ic)=hidden?(Array.Empty<PlaceItemRow>(),false):Limit(b.mGridItems,
            item=>VisiblePlaceItem(item,rows),item=>new PlaceItemRow((int)item.mGridItemType*100+item.mGridY*9+item.mGridX,
            (int)item.mGridItemType,item.mGridY+1,item.mGridX+1,
            item.mGridItemType==GridItemType.Crater&&item.mGridItemCounter<=18000?item.mGridItemCounter:null),item=>item.id,MaxPlaceItems);
        GridCenter[] centers=null;
        // Public current board lattice, measured by native cell-to-pixel.
        // No plant, zombie or future wave data inferred. Hide obscured columns.
        if(includeGridCenters)
        {
            centers=new GridCenter[rows*Constants.GRIDSIZEX];
            for(int row=0;row<rows;row++)for(int col=0;col<Constants.GRIDSIZEX;col++)
            {
                int x=b.GridToPixelX(col,row)+40,y=b.GridToPixelY(col,row)+40;
                bool known=cobColumns[col]&&x is >=-4096 and <=4096&&y is >=-4096 and <=4096;
                centers[row*Constants.GRIDSIZEX+col]=new(row+1,col+1,known?x:null,known?y:null);
            }
        }
        return new Frame(epoch,tick,wave,waveStart,confirmedLead,true,active,b.mSunMoney,mode,modeId,OriginalScene(b.mBackground),rows,Constants.GRIDSIZEX,hidden,
            seeds,plants,zombies,seedsCut,pc,zc,items,ic,centers);
    }

    private static T[] Changed<T>(T[] before,T[] after,Func<T,int> id)
    {
        var old=before.ToDictionary(id);
        return after.Where(x=>!old.TryGetValue(id(x),out var oldX)||!EqualityComparer<T>.Default.Equals(x,oldX)).ToArray();
    }
    private static int[] Removed<T>(T[] before,T[] after,Func<T,int> id)
    {
        var ids=after.Select(id).ToHashSet();
        return before.Select(id).Where(i=>!ids.Contains(i)).ToArray();
    }

    // Supply the cursor of a prior *complete* frame to request a delta. A missed
    // or expired base always returns full/reset. Same tick is never re-scanned;
    // it is explicitly unchanged only for a complete available cursor.
    internal object Read(LawnApp app,long epoch,int tick,int wave,int? waveStart,long? baseEpoch=null,int? baseTick=null,int? confirmedLead=null,bool includeGrid=false,Func<object> rejectFactory=null,bool includeHealth=false,bool includeCobCooldown=false,bool includePlantGeometry=false,bool includeGridCenters=false,Func<object> dropsFactory=null)
    {
        Board board=app?.mBoard;
        // If an inactive/modal/fog transition happened without a tick increment,
        // never return the earlier now-hidden information from the cache.
        bool invalidated=current!=null&&(gridRequested!=includeGrid||rejectRequested!=(rejectFactory!=null)||healthRequested!=includeHealth||cobCooldownRequested!=includeCobCooldown||plantGeometryRequested!=includePlantGeometry||gridCentersRequested!=includeGridCenters||!ReferenceEquals(identity,board)||current.Epoch!=epoch||current.Tick>tick||
            current.Active!=Active(app)||current.Available!=Available(app)||(current.Tick==tick&&current.Hidden!=HideEnemies(app)));
        if(invalidated)Clear();
        identity=board;gridRequested=includeGrid;rejectRequested=rejectFactory!=null;healthRequested=includeHealth;cobCooldownRequested=includeCobCooldown;plantGeometryRequested=includePlantGeometry;gridCentersRequested=includeGridCenters;
        bool sameSample=current!=null&&current.Tick==tick;
        if(!sameSample)
        {
            previous=current;
            current=Capture(app,epoch,tick,wave,waveStart,confirmedLead,includeHealth,includeCobCooldown,includePlantGeometry,includeGridCenters);
            // Request-only. When in the ordinary fully visible scene, use
            // native occupancy; hidden cells are withheld until a checked
            // public visibility projection can identify them.
            if(includeGrid&&current.Complete)
            {
                bool[] columns=VisibleColumns(app,board);
                gridCooldown=GridCooldownProjection.Capture(board,current.Rows,columns);
            } else gridCooldown=null;
            plantReject=current.Complete?rejectFactory?.Invoke():null;
        }
        var c=current;
        string kind="full";
        PlantRow[] plants=c.Plants;
        ZombieRow[] zombies=c.Zombies;
        int[] removedPlants=Array.Empty<int>(),removedZombies=Array.Empty<int>();
        bool reset=baseEpoch.HasValue||baseTick.HasValue;
        if(!invalidated&&c.Complete&&baseEpoch==epoch&&baseTick.HasValue)
        {
            if(sameSample&&baseTick.Value==c.Tick)
            {
                kind="unchanged";reset=false;
                plants=Array.Empty<PlantRow>();zombies=Array.Empty<ZombieRow>();
            }
            else if(previous is {Complete:true} p&&p.Epoch==epoch&&p.Tick==baseTick.Value)
            {
                kind="delta";reset=false;
                plants=Changed(p.Plants,c.Plants,x=>x.id);
                zombies=Changed(p.Zombies,c.Zombies,x=>x.id);
                removedPlants=Removed(p.Plants,c.Plants,x=>x.id);
                removedZombies=Removed(p.Zombies,c.Zombies,x=>x.id);
            }
        }
        return new {ok=true,kind,reset,baseTick=kind=="delta"?baseTick:null,epoch=c.Epoch,tick=c.Tick,wave=c.Wave,waveStart=c.WaveStart,confirmedNextWaveIn=c.Lead,
            boardAvailable=c.Available,active=c.Active,sun=c.Sun,mode=c.Mode,modeId=c.ModeId,scene=c.Scene,rows=c.Rows,cols=c.Cols,
            complete=c.Complete,truncated=new {seeds=c.SeedsCut,plants=c.PlantsCut,zombies=c.ZombiesCut,placeItems=c.PlaceItemsCut},
            enemiesHidden=c.Hidden,seeds=c.Seeds,plants,zombies,removedPlants,removedZombies,
            placeItemsHidden=c.Hidden||c.PlaceItemsCut,placeItems=c.PlaceItemsCut?Array.Empty<PlaceItemRow>():c.PlaceItems,
            ordinaryDrops=c.Active?dropsFactory?.Invoke():null,entityHealth=includeHealth,cobCooldown=includeCobCooldown,plantGeometry=includePlantGeometry,gridCenters=includeGridCenters?c.Centers:null,gridCooldown=includeGrid?gridCooldown:null,plantReject=rejectRequested?plantReject:null,
            limits=new {seeds=MaxSeeds,plants=MaxPlants,zombies=MaxZombies,placeItems=MaxPlaceItems,scans=ScanBudget}};
    }
}
#endif
