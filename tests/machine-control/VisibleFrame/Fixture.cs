// These state-only doubles exercise the actual projection/cache/delta class;
// they cannot establish visibility or timing in the real graphical game.
using System.Collections.Generic;

namespace Lawn
{
    public enum SeedType { None=-1, Peashooter=0, Iceshroom=14, Cobcannon=47, Imitater=48 }
    public enum GameScenes { Menu, Playing }
    public enum GameMode { Adventure, ChallengeInvisighoul }
    public enum BackgroundType { Num1Day,Num2Night,Num3Pool,Num4Fog,Num5Roof,Num6Boss,Greenhouse }
    public enum PlantOnBungeeState { NotOnBungee, RisingWithBungee }
    public enum ZombieType { Invalid=-1, Normal, Snorkel=11,Digger=17,Bungee=20,Boss=25 }
    public enum ZombieHeight { ZombieNormal,DraggedUnder,GettingBungeeDropped }
    public enum ZombiePhase {ZombieNormal, ZombieDying, ZombieBurned, ZombieMowered, BungeeDiving, BungeeDivingScreaming, BungeeAtBottom, BungeeGrabbing, BungeeRising, BungeeHitOuchy, BungeeCutscene, PolevaulterPreVault, PolevaulterInVault, PolevaulterPostVault, RisingFromGrave, JackInTheBoxRunning, JackInTheBoxPopping, BobsledSliding, BobsledBoarding, BobsledCrashing, PogoBouncing, PogoHighBounce1, PogoHighBounce2, PogoHighBounce3, PogoHighBounce4, PogoHighBounce5, PogoHighBounce6, PogoForwardBounce2, PogoForwardBounce7, NewspaperReading, NewspaperMaddening, NewspaperMad, DiggerTunneling, DiggerRising, DiggerTunnelingPauseWithoutAxe, DiggerRiseWithoutAxe, DiggerStunned, DiggerWalking, DiggerWalkingWithoutAxe, DiggerCutscene, DancerDancingIn, DancerSnappingFingers, DancerSnappingFingersWithLight, DancerSnappingFingersHold, DancerDancingLeft, DancerWalkToRaise, DancerRaiseLeft1, DancerRaiseRight1, DancerRaiseLeft2, DancerRaiseRight2, DancerRising, DolphinWalking, DolphinIntoPool, DolphinRiding, DolphinInJump, DolphinWalkingInPool, DolphinWalkingWithoutDolphin, SnorkelWalking, SnorkelIntoPool, SnorkelWalkingInPool, SnorkelUpToEat, SnorkelEatingInPool, SnorkelDownFromEat, ZombiquariumAccel, ZombiquariumDrift, ZombiquariumBackAndForth, ZombiquariumBite, CatapultLaunching, CatapultReloading, GargantuarThrowing, GargantuarSmashing, ImpGettingThrown, ImpLanding, BalloonFlying, BalloonPopping, BalloonWalking, LadderCarrying, LadderPlacing, BossEnter, BossIdle, BossSpawning, BossStomping, BossBungeesEnter, BossBungeesDrop, BossBungeesLeave, BossDropRv, BossHeadEnter, BossHeadIdleBeforeSpit, BossHeadIdleAfterSpit, BossHeadSpit, BossHeadLeave, YetiRunning, SquashPreLaunch, SquashRising, SquashFalling, SquashDoneFalling}
    public class SeedPacket {
        public SeedType mPacketType,mImitaterType;
        public bool mRefreshing,mActive=true,mVisible=true,Ready=true;
        public int mRefreshTime,mRefreshCounter;
        public bool CanPickUp()=>Ready;
    }
    public class SeedBank {
        public int mNumPackets;
        public bool mVisible=true;
        public SeedPacket[] mSeedPackets=new SeedPacket[10];
    }
    public enum PlantState { CobcannonReady, CobcannonArming, CobcannonLoading, CobcannonFiring }
    public class Plant {
        public int mX,mY;
        public PlantState mState; public int mStateCountdown,mShootingCounter; public Reanimation mBodyReanimID; public bool OnGround=true; public bool NotOnGround()=>!OnGround;
        public int ControlId,mRow,mPlantCol,mPlantHealth=300,mPlantMaxHealth=300;
        public SeedType mSeedType=SeedType.Peashooter,mImitaterType=SeedType.None;
        public bool mDead,mSquished,mVisible=true,mIsAsleep;
        public PlantOnBungeeState mOnBungeeState;
        public Sexy.TRect GetPlantRect()=>new(40+mPlantCol*80+10,mSeedType==SeedType.Cobcannon?140:60);
    }
    public class Reanimation {public bool mActive,mDead;public int mFrameCount,mFrameStart,mLoopCount;public float mAnimTime,mAnimRate; public object mDefinition=new(); public Sexy.TodLib.ReanimLoopType mLoopType; public bool TrackExists(string s)=>true; public void GetFramesForLayer(string s,out short start,out short count){start=0;count=(short)(s=="charge"?15:42);}}
    public static class GlobalMembersReanimIds { public const string ReanimTrackId_anim_charge="charge", ReanimTrackId_anim_shooting="shooting"; }
    public enum HelmType {None,TrafficCone,Pail}
    public enum ShieldType {None,Door,Newspaper}
    public class Zombie {
        public int ControlId,mRow,mBodyHealth=200,mZombieAge,mChilledCounter,mIceTrapCounter,mButteredCounter,mPhaseCounter,mHelmHealth,mHelmMaxHealth,mShieldHealth,mShieldMaxHealth;
        public HelmType mHelmType;public ShieldType mShieldType;
        public Reanimation mBodyReanimID;
        public float mPosX,mPosY=150;
        public bool mVisible=true,mDead,OnBoard=true;
        public ZombieType mZombieType=ZombieType.Normal;
        public ZombieHeight mZombieHeight;
        public ZombiePhase mZombiePhase;
        public Sexy.TRect mZombieRect=new(36,42),mZombieAttackRect=new(50,20);
        public (int AttackLeft,int AttackWidth,int HurtLeft,int HurtWidth) ObserveHorizontalCollision()=>
            ((int)mPosX+mZombieAttackRect.mX,mZombieAttackRect.mWidth,(int)mPosX+mZombieRect.mX,mZombieRect.mWidth);
        public bool IsDeadOrDying()=>mDead||mZombiePhase is ZombiePhase.ZombieDying or ZombiePhase.ZombieBurned;
        public bool IsOnBoard()=>OnBoard;
    }
    public enum GridItemType { None,Gravestone,Crater,Ladder }
    public class GridItem {
        public bool mDead;public int mGridY,mGridX,mGridItemCounter;
        public GridItemType mGridItemType;
    }
    public class Board {
        public bool mPaused,SixRows=true,Fog,Award,Dialog,Conveyor;
        public float mFogOffset=0;public byte[,] mGridCelFog=new byte[9,7]{{1,0,0,0,0,0,0},{0,0,0,0,0,0,0},{0,0,0,0,0,0,0},{0,0,0,0,0,0,0},{0,0,0,0,0,0,0},{0,0,0,0,0,0,0},{0,0,0,0,0,0,0},{0,0,0,0,0,0,0},{0,0,0,0,0,0,0}};
        public int GridToPixelX(int c,int r)=>40+c*80;
        public int GridToPixelY(int c,int r)=>80+r*(SixRows?85:100);
        public bool HasConveyorBeltSeedBank()=>Conveyor;
        public int mTimeStopCounter,mSunMoney;
        public int[] mIceTimer=new int[6];
        public bool[,] IceCovered=new bool[9,6];
        public bool IsIceAt(int c,int r)=>IceCovered[c,r];
        public BackgroundType mBackground=BackgroundType.Num3Pool;
        public SeedBank mSeedBank=new();
        public List<Plant> mPlants=new();
        public List<GridItem> mGridItems=new();
        public List<Zombie> mZombies=new();
        public int GetCurrentPlantCost(SeedType t,SeedType i)=>t==SeedType.Cobcannon?550:100;
        public bool StageHas6Rows()=>SixRows;
        public bool StageHasFog()=>Fog;
        public bool CanInteractWithBoardButtons()=>!mPaused&&!Dialog;
        public bool HasLevelAwardDropped()=>Award;
    }
    public class LawnApp {
        public Board mBoard=new();
        public GameScenes mGameScene=GameScenes.Playing;
        public GameMode mGameMode=GameMode.Adventure;
        public bool mEasyPlantingCheat,Storm,Ordinary=true;
        public bool IsAdventureMode()=>Ordinary;
        public bool IsQuickPlayMode()=>false;
        public bool IsSurvivalMode()=>false;
        public bool IsStormyNightLevel()=>Storm;
    }
}
namespace Sexy { public record struct TRect(int mX,int mWidth); public static class Constants {public const int GRIDSIZEX=9,BOARD_EXTRA_ROOM=0; public const float S=1; public static class New {public const int Board_GridCellSizeX=80;} } }

namespace Sexy.TodLib { public enum ReanimLoopType { PlayOnceAndHold } public static class ReanimatorXnaHelpers { public static float SECONDS_PER_UPDATE=.01f; } }
