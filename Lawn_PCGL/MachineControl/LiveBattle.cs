#if PVZ_MACHINE_CONTROL
using System;
using System.Linq;
using Sexy;
namespace Lawn.MachineControl;

// Manual collection is not AvZ autocollect. A live controller must explicitly
// request each visible ordinary drop; level rewards use their own transition.
internal sealed partial class GameBridge
{
    internal static bool LiveOrdinaryDrop(Coin c)=>c!=null && !c.mDead && c.mVisible && !c.mIsBeingCollected &&
        (AutoCollect.Eligible(c,AutoCollect.DefaultMask) || c.mType is CoinType.PresentPlant or CoinType.Chocolate);
    internal static bool LiveSpecialAt(Board b,int x,int y)=>b.mCoins.Any(c=>!c.mDead && c.mVisible &&
        !c.mIsBeingCollected && !LiveOrdinaryDrop(c) && c.MouseHitTest(x,y,out _));
    internal static bool LiveSpecialAtCell(Board b,int row,int col)=>LiveSpecialAt(b,
        (int)((b.GridToPixelX(col-1,row-1)+40)*Constants.S),(int)((b.GridToPixelY(col-1,row-1)+40)*Constants.S));
    internal static string LiveCollect(LawnApp app,Coin c)
    {
        var b=app.mBoard;
        if(!Active(app)||!LiveOrdinaryDrop(c)||!b.mCoins.Contains(c)) return "collect-unavailable";
        return LiveClickDrop(app,b,c,false);
    }
    internal static string LiveClickDrop(LawnApp app,Board b,Coin c,bool award)
    {
        var pos=b.GetAbsPos();var wm=app.mWidgetManager;
        if(wm==null||wm.mActualDownButtons!=0||wm.mDownButtons!=0||wm.mLastDownWidget!=null||b.mCursorObject.mCursorType!=CursorType.Normal)return "cursor-busy";
        // Rewards and plants in wrapping can have a native vertical hit region
        // above their sprite. Test the true bounds without collecting anything else.
        int x=(int)((c.mPosX+c.mWidth/2f)*Constants.S);
        foreach(int offset in new[]{0,-60,-30})
        {
            int y=(int)((c.mPosY+c.mHeight/2f+offset)*Constants.S);
            int ax=(int)pos.x+x,ay=(int)pos.y+y;
            if(x<0||y<0||x>=b.mWidth||y>=b.mHeight||wm.GetWidgetAt(ax,ay)!=b)continue;
            if(!award && LiveSpecialAt(b,x,y))continue;
            b.MouseHitTest(x,y,out var h,false);
            if(h.mObjectType!=GameObjectType.Coin||!ReferenceEquals(h.mObject,c))continue;
            wm.MouseMove(ax,ay);b.mMenuButton.Update();b.mStoreButton?.Update();
            b.MouseHitTest(x,y,out h,false);
            if(h.mObjectType!=GameObjectType.Coin||!ReferenceEquals(h.mObject,c))continue;
            wm.MouseDown(ax,ay,1);wm.MouseUp(ax,ay,1);
            return ReferenceEquals(app.mBoard,b)&&c.mIsBeingCollected?(award?"award-collected":"collected"):(award?"award-unconfirmed":"collect-unconfirmed");
        }
        return award?"award-occluded":"occluded";
    }
}

internal sealed partial class LiveBridge
{
    private sealed record PublicCob(int id,int row,int col,string phase,bool ready,int? cooldown);
    private const int DefaultAim=875;
    private static bool ShovelLayer(Board b,Plant p)
    {
        if(p.mSeedType==SeedType.Gravebuster)return false;
        int c=p.mPlantCol,r=p.mRow;
        var normal=b.GetTopPlantAt(c,r,TopPlant.DiggingOrder);
        var shell=b.GetTopPlantAt(c,r,TopPlant.OnlyPumpkin);
        // A covered lily/pot is not reachable. A pumpkin is only removed
        // where its native ring hit confirms that exact object on commit.
        if(ReferenceEquals(shell,p))return true;
        return ReferenceEquals(normal,p) && !(shell!=null && p.mSeedType is (SeedType.Lilypad or SeedType.Flowerpot));
    }
    private static bool SourceVisible(bool[] cols,Plant p)=>p.mPlantCol>=0&&p.mPlantCol+1<cols.Length&&cols[p.mPlantCol]&&cols[p.mPlantCol+1];
    private static bool SourceReady(Plant p)=>p.mSeedType==SeedType.Cobcannon && p.mState==PlantState.CobcannonReady && !p.NotOnGround() && !p.mIsAsleep && p.mOnBungeeState==PlantOnBungeeState.NotOnBungee;
    private static string LiveFire(LawnApp app,ActionSpec action,int col100)
    {
        var b=app.mBoard;
        var p=b.mPlants.Find(p=>p.ControlId==action.plantId&&p.mRow+1==action.row&&p.mPlantCol+1==action.col&&PlantVisible(p,Rows(b))&&p.mSeedType==SeedType.Cobcannon);
        if(p==null||!SourceVisible(OrdinaryGridVisibility.CaptureColumns(app,b),p))return "cob-target-changed";
        if(!SourceReady(p))return "cob-not-ready";
        var dest=CobControl.Target(b,action.targetRow,col100);
        if(dest==null)return "invalid-cob-target";
        if(GameBridge.LiveSpecialAt(b,dest.Value.X,dest.Value.Y))return "cob-target-occluded";
        return CobControl.Fire(app,action.row,action.col,action.targetRow,col100);
    }
}
#endif
