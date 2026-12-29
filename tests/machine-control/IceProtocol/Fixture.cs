// Narrow test doubles for the ice selection policy, not a substitute for in-game QA.
namespace Lawn
{
    public enum SeedType { Peashooter=0, Fumeshroom=10, Iceshroom=14, InstantCoffee=35, Imitater=48 }
    public enum GameScenes { Menu, Playing }
    public enum CursorType { Normal, Plant }
    public enum PlantOnBungeeState { NotOnBungee, GettingGrabbedByBungee }
    public enum PlantingReason { Ok, NotHere }
    public class CursorObject { public CursorType mCursorType; }
    public class SeedPacket
    {
        public SeedType mPacketType,mImitaterType;
        public bool Ready=true;
        public bool CanPickUp()=>Ready;
    }
    public class SeedBank
    {
        public int mNumPackets;
        public SeedPacket[] mSeedPackets;
    }
    public class Plant
    {
        public SeedType mSeedType;
        public bool mDead,mSquished;
        public bool mVisible=true,mIsAsleep=true;
        public int mWakeUpCounter;
        public PlantOnBungeeState mOnBungeeState;
    }
    public struct PlantsOnLawn { public Plant mNormalPlant,mFlyingPlant; }
    public class Board
    {
        public bool mPaused, Night, SixRows=true, Conveyor, Award;
        public int mTimeStopCounter,mMainCounter;
        public SeedBank mSeedBank;
        public CursorObject mCursorObject=new();
        public readonly PlantsOnLawn[,] At=new PlantsOnLawn[9,6];
        public readonly bool[,] Illegal=new bool[9,6];
        public bool CanInteractWithBoardButtons()=>!mPaused;
        public bool HasLevelAwardDropped()=>Award;
        public bool StageIsNight()=>Night;
        public bool StageHas6Rows()=>SixRows;
        public bool HasConveyorBeltSeedBank()=>Conveyor;
        public void GetPlantsOnLawn(int x,int y,ref PlantsOnLawn result)=>result=At[x,y];
        public PlantingReason CanPlantAt(int x,int y,SeedType type)=>Illegal[x,y]?PlantingReason.NotHere:PlantingReason.Ok;
    }
    public class LawnApp
    {
        public Board mBoard;
        public bool mEasyPlantingCheat;
        public GameScenes mGameScene=GameScenes.Playing;
        public bool IsAdventureMode()=>true;
        public bool IsQuickPlayMode()=>false;
        public bool IsSurvivalMode()=>false;
    }
}
namespace Lawn.MachineControl
{
    internal class WaveControl { internal readonly record struct Card(int Seed,int Row,int Col); }
}

namespace Sexy { public static class Constants { public const int GRIDSIZEX=9; } }
