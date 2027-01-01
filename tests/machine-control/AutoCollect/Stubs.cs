// No game executable or assets are required for scheduler tests. Only the
// fields read by production AutoCollect are modeled; native click truth is
// verified independently in actual-game integration tests.
using System.Collections.Generic;
namespace Sexy
{
    public static class Constants {public static float S=1f;}
    public class WidgetManager {public int mActualDownButtons,mDownButtons,mUpdateCnt,mLastInputUpdateCnt=-1;public object mLastDownWidget;}
}
namespace Lawn
{
    public enum CoinType {None,Silver,Gold,Diamond,Sun,Smallsun,Largesun,Reward,PresentPlant=16,Chocolate=20}
    public class Coin
    {
        public bool mDead,mVisible=true,mIsBeingCollected;
        public float mPosX=100,mPosY=100;
        public int mWidth=10,mHeight=10,ControlId;
        public CoinType mType;
    }
    public enum CursorType {Normal,Busy}
    public class Cursor {public CursorType mCursorType;}
    public class Board
    {
        public readonly List<Coin> mCoins=new();
        public Cursor mCursorObject=new();
        public int mWidth=800,mHeight=480;
    }
    public class LawnApp {public Board mBoard=new();public Sexy.WidgetManager mWidgetManager=new();public bool mTodCheatKeys;}
}
