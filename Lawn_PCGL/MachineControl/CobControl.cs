#if PVZ_MACHINE_CONTROL
using System;
using System.Linq;
using Sexy;
using Sexy.TodLib;

namespace Lawn.MachineControl;

// Desktop ordinary-input adapter. No direct writes to plants, projectiles, counters, or RNG.
internal static class CobControl
{
    internal static object VisibleCobs(LawnApp app)
    {
        if (app.mBoard == null || app.mGameScene != GameScenes.Playing) return Array.Empty<object>();
        return app.mBoard.mPlants.Where(IsVisibleCob).Select(p => new {
            id = p.ControlId, row = p.mRow+1, col = p.mPlantCol+1, phase = p.mState.ToString(),
            ready = p.mState==PlantState.CobcannonReady && !p.NotOnGround()
        }).ToArray();
    }

    // Input transparency is not collection eligibility: never collect gifts here.
    internal static bool PassiveDropAt(Board b,Coin hit,int x,int y)
    {
        bool Passive(Coin c) => c!=null && !c.mDead && !c.mIsBeingCollected &&
            (AutoCollect.Eligible(c,AutoCollect.DefaultMask) ||
             c.mType is CoinType.PresentPlant or CoinType.Chocolate);
        if(!Passive(hit))return false;
        // A normal pickup may be drawn above another, interactive reward.
        // Respect any such reward at the same actual native hit point.
        foreach(var c in b.mCoins)
            if(!Passive(c) && c.MouseHitTest(x,y,out _))return false;
        return true;
    }
    private static bool IsVisibleCob(Plant p) => p != null && p.mSeedType == SeedType.Cobcannon && !p.mDead && p.mVisible;
    private static bool Active(LawnApp app) =>
        app.mGameScene == GameScenes.Playing &&
        app.mBoard is {mPaused:false, mTimeStopCounter:0, mCursorObject:not null, mSeedBank:not null} b &&
        b.CanInteractWithBoardButtons() && !b.HasLevelAwardDropped() &&
        !app.mEasyPlantingCheat && !app.mTodCheatKeys &&
        (app.IsAdventureMode() || app.IsQuickPlayMode() || app.IsSurvivalMode());

    // Original AvZ col is the *crosshair* (column 1 = first cell center),
    // not the projectile's upper-left sprite position. NEXT's board begins
    // at LAWN_XMIN rather than assuming the PC original's x=40.
    // Hundredths preserve common script targets such as 7.70 and 8.80.
    internal static (int X, int Y)? Target(Board b,int row,int col100)
    {
        if (row < 1 || row > (b.StageHas6Rows()?6:5) || col100 < 50 || col100 > 950) return null;
        int px = Constants.LAWN_XMIN - 40 + (int)Math.Round(80 * col100 / 100.0, MidpointRounding.AwayFromZero);
        int x = (int)Math.Round(px * Constants.S,MidpointRounding.AwayFromZero);
        int logicalX = (int)(x*Constants.IS);
        if (x < Constants.LAWN_XMIN*Constants.S || logicalX<Constants.LAWN_XMIN) return null;
        // CobCannonFire subtracts 47 before deriving the projectile's row.
        // In roof levels row classification changes with x; refuse an
        // ambiguous click rather than aim at the wrong lane.
        int targetGridX = b.PixelToGridXKeepOnBoard(logicalX-47,0);
        int py = b.GridToPixelY(targetGridX,row-1)+40;
        int y = (int)Math.Round(py*Constants.S,MidpointRounding.AwayFromZero);
        if (y < Constants.LAWN_YMIN*Constants.S ||
            b.PixelToGridYKeepOnBoard(logicalX-47,(int)(y*Constants.IS)) != row-1) return null;
        return (x,y);
    }

    internal static string Fire(LawnApp app,int sourceRow,int sourceCol,int targetRow,int targetCol100)
    {
        if (!Active(app)) return "inactive";
        Board b=app.mBoard;
        var wm=app.mWidgetManager;
        if (wm == null || wm.mActualDownButtons != 0 || wm.mDownButtons != 0 || wm.mLastDownWidget != null)
            return "user-dragging";
        if (b.mCursorObject.mCursorType != CursorType.Normal) return "cursor-busy";
        if (sourceRow < 1 || sourceRow > (b.StageHas6Rows()?6:5) || sourceCol < 1 || sourceCol >= Constants.GRIDSIZEX)
            return "invalid-cob-source";
        var target=Target(b,targetRow,targetCol100);
        if (!target.HasValue) return "invalid-cob-target";
        var cob=b.mPlants.Find(p=>IsVisibleCob(p) && p.mRow==sourceRow-1 && p.mPlantCol==sourceCol-1);
        if (cob==null) return "no-such-cob";
        if (cob.mState != PlantState.CobcannonReady || cob.NotOnGround()) return "cob-not-ready";

        var pos=b.GetAbsPos();
        int ax=(int)pos.x, ay=(int)pos.y;
        var dest=target.Value;
        if (wm.GetWidgetAt(ax+dest.X,ay+dest.Y)!=b) return "cob-target-occluded";

        bool Hit(int x,int y,out HitResult hit)
        {
            hit=default;
            if (wm.GetWidgetAt(ax+x,ay+y)!=b) return false;
            wm.MouseMove(ax+x,ay+y);
            b.mMenuButton.Update(); b.mStoreButton?.Update();
            b.MousePressHitTest(x,y,out hit,touchPress:false);
            return true;
        }
        void Click(int x,int y)
        {
            wm.MouseDown(ax+x,ay+y,1);
            wm.MouseUp(ax+x,ay+y,1);
        }

        int col=sourceCol-1, row=sourceRow-1;
        var (sx,sy)=(0,0);
        bool found=false, close=false, coinPoint=false; int cx=0,cy=0,probe=0;
        string[] hits=ExactPerf.Enabled?new string[6]:null;
        // Pick a true engine hit on this exact two-cell plant. A pumpkin,
        // a coin, another widget or another cob can occlude a nominal center.
        foreach (var offset in new[]{(40,40),(120,40),(25,20),(55,20),(105,20),(135,20)})
        {
            int x=(int)((b.GridToPixelX(col,row)+offset.Item1)*Constants.S);
            int y=(int)((b.GridToPixelY(col,row)+offset.Item2)*Constants.S);
            bool onBoard=Hit(x,y,out var hit);
            if(hits!=null)hits[probe++]=!onBoard?"widget":hit.mObjectType.ToString();
            if(!onBoard)continue;
            bool exact=hit.mObjectType==GameObjectType.Plant&&ReferenceEquals(hit.mObject,cob);
            // Only ordinary combat drops can be transparent for a machine-selected source.
            // Keep other widgets, special pickups, other underlying plants and local input exclusive.
            bool pickup=!exact&&hit.mObjectType==GameObjectType.Coin&&hit.mObject is Coin coin&&
                PassiveDropAt(b,coin,x,y)&&
                b.MouseHitTestPlant(x,y,out var under,false)&&under.mObjectType==GameObjectType.Plant&&
                ReferenceEquals(under.mObject,cob);
            if(!exact&&!pickup)continue;
            long dx=(long)dest.X-x,dy=(long)dest.Y-y;
            // Original UI refuses the second click for 30 updates if its
            // distance is <50 widget pixels. No counter change or wait bypass.
            if (dx*dx+dy*dy<2500) {close=true;continue;}
            if(pickup){if(!coinPoint){cx=x;cy=y;coinPoint=true;}continue;}
            (sx,sy)=(x,y);found=true;break;
        }
        if(found) Click(sx,sy);
        else if(coinPoint){
            // Invoke the very same source-plant handler as Board.MouseDown. The object was
            // resolved by ordinary board hit-testing, not by picking through a widget/plant.
            cob.MouseDown(cx,cy,1);
        }else{
            if(!close&&hits!=null)Console.Error.WriteLine($"[AvZ] cob-source-occluded tick={b.mMainCounter} row={sourceRow} col={sourceCol} hits={string.Join(",",hits)}");
            return close?"cob-target-too-close":"cob-source-occluded";
        }
        if (b.mCursorObject.mCursorType != CursorType.CobcannonTarget || !ReferenceEquals(b.mCursorObject.mCobCannonPlantID,cob))
            return "cob-selection-rejected";

        try
        {
            // Re-check with the selected cursor. Only the engine's ordinary
            // None hit will dispatch MouseDownCobcannonFire on desktop.
            if (!Hit(dest.X,dest.Y,out var hit) || hit.mObjectType != GameObjectType.None)
                return "cob-target-occluded";
            if (!Active(app) || cob.mDead || cob.mState != PlantState.CobcannonReady || cob.NotOnGround())
                return "cob-not-ready";
            if (b.mCobCannonCursorDelayCounter>0 &&
                TodCommon.Distance2D(dest.X,dest.Y,b.mCobCannonMouseX,b.mCobCannonMouseY)<50f)
                return "cob-target-too-close";
            Click(dest.X,dest.Y);
            if (cob.mState!=PlantState.CobcannonFiring) return "cob-fire-rejected";
            // A true receipt means stock game's ready->firing transition at the
            // requested aim, not merely that the two clicks were dispatched.
            int logicalX=(int)(dest.X*Constants.IS);
            int logicalY=(int)(dest.Y*Constants.IS);
            return cob.mTargetX==logicalX-47 && cob.mTargetY==logicalY ? "fired" : "fired-unconfirmed";
        }
        finally
        {
            // Drop only the targeting cursor acquired by this command; don't
            // manipulate counters or cancel a user's pre-existing cursor/drag.
            if (b.mCursorObject.mCursorType==CursorType.CobcannonTarget && ReferenceEquals(b.mCursorObject.mCobCannonPlantID,cob))
                b.ClearCursor();
        }
    }
}
#endif
