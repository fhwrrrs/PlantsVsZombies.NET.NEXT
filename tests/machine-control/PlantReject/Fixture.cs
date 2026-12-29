// Policy-only doubles for the read boundary. Native CanPlantAt behavior is
// independently compared against real ordinary gameplay in live.py.
using System.Collections.Generic;
namespace Sexy
{
    public static class Constants { public const int GRIDSIZEX=9,BOARD_EXTRA_ROOM=100;public static float S=1;public static class New{public const int Board_GridCellSizeX=80;} }
}
namespace Lawn
{
    public enum GameScenes{Menu,Playing}
    public enum GameMode{Adventure,Intro,ChallengeInvisighoul}
    public enum SeedType{None=-1,Peashooter=0,Sunflower=1,Lilypad=16,Cobcannon=47,Imitater=48}
    public enum GridItemType{None,Gravestone,Crater,ScaryPot}
    public class SeedPacket{public SeedType mPacketType=SeedType.None,mImitaterType=SeedType.None;public bool mVisible=true;}
    public class SeedBank{public bool mVisible=true;public int mNumPackets;public SeedPacket[] mSeedPackets=new SeedPacket[10];}
    public class Plant {public bool mVisible=true,OffGround;public int mPlantHealth=300;public bool NotOnGround()=>OffGround;}
    public class GridItem {public bool mDead;public GridItemType mGridItemType;public int mGridItemCounter;}
    public class Board
    {
        public bool mPaused,Fog,Pool=true,Dialog,Award,Conveyor;
        public int mTimeStopCounter,Calls;
        public object mChallenge=new(),mCursorObject=new();
        public SeedBank mSeedBank=new();
        public List<Plant> mPlants=new();public List<GridItem> mGridItems=new();
        public float mFogOffset;
        public int[,] mGridCelFog=new int[9,7];
        public bool CanInteractWithBoardButtons()=>!Dialog;public bool HasLevelAwardDropped()=>Award;
        public bool HasConveyorBeltSeedBank()=>Conveyor;public bool StageHas6Rows()=>Pool;public bool StageHasFog()=>Fog;
        public int GridToPixelX(int col,int row)=>140+80*col;
        public PlantingReason CanPlantAt(int col,int row,SeedType type){Calls++;return (PlantingReason)((col+row+(int)type)%14);}
    }
    public class LawnApp
    {
        public GameScenes mGameScene=GameScenes.Playing;public GameMode mGameMode=GameMode.Adventure;
        public bool mEasyPlantingCheat,mTodCheatKeys,Storm,Bowling,Ordinary=true;
        public object mPlayerInfo=new();
        public Board mBoard=new();
        public bool IsAdventureMode()=>Ordinary;public bool IsQuickPlayMode()=>false;public bool IsSurvivalMode()=>false;
        public bool IsStormyNightLevel()=>Storm;public bool IsWallnutBowlingLevel()=>Bowling;
    }
}
