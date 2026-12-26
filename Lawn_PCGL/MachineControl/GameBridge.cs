#if PVZ_MACHINE_CONTROL
using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using Sexy;

namespace Lawn.MachineControl;

internal sealed class GameBridge
{
    internal static GameBridge Instance { get; private set; }
    private readonly Protocol protocol = new();
    private readonly StdioChannel channel = new();
    internal static bool ControlRun { get; private set; }
    internal static bool Start()
    {
        if (!Console.IsInputRedirected || !Console.IsOutputRedirected) return false;
        var bridge = new GameBridge();
        Instance = bridge;
        ControlRun = true;
        new Thread(() => bridge.channel.Run(Console.In, Console.Out))
            { IsBackground = true, Name = "PvZ control stdio" }.Start();
        return true;
    }

    private static bool Active(LawnApp app) => app.mGameScene == GameScenes.Playing &&
        app.mBoard is { mPaused: false, mTimeStopCounter: 0, mSeedBank: not null,
                        mCursorObject: not null } board && board.CanInteractWithBoardButtons() &&
        !app.mEasyPlantingCheat && !board.HasLevelAwardDropped() &&
        (app.IsAdventureMode() || app.IsQuickPlayMode() || app.IsSurvivalMode());

    internal void BeforeUpdate(LawnApp app)
    {
        if (channel.Ended) { protocol.Disconnect(); Instance = null; return; }
        Board b = app.mBoard;
        protocol.Step(b, Active(app), b?.mMainCounter ?? 0, input => Dispatch(app,input));
        channel.Poll(s => protocol.Request(s, page => Snapshot(app,page)));
    }

    private static object Snapshot(LawnApp app, int page)
    {
        Board b = app.mBoard;
        if (b?.mSeedBank == null || app.mGameScene != GameScenes.Playing)
            return new { scene = app.mGameScene.ToString(), mode = app.mGameMode.ToString() };
        const int size = 64;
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
                new { id = p.ControlId, type = p.mSeedType.ToString(), row = p.mRow+1, col = p.mPlantCol+1,
                    hp = p.mPlantHealth, phase = p.mState.ToString() }).ToArray(),
            enemiesHidden = hideEnemies, zombies = enemies,
            coins = b.mCoins.Skip(page*size).Take(size).Where(c => !c.mDead && c.mVisible && !c.mIsBeingCollected)
                .Select(c => new { id = c.ControlId, type = c.mType.ToString(), x = c.mPosX, y = c.mPosY }).ToArray()
        };
    }

    private static string Dispatch(LawnApp app, Protocol.Input a)
    {
        if (!Active(app)) return "inactive";
        Board b = app.mBoard;
        var wm = app.mWidgetManager;
        if (wm.mActualDownButtons != 0 || wm.mDownButtons != 0 || wm.mLastDownWidget != null) return "user-dragging";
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
        if (wm.GetWidgetAt(ax,ay) != b) return "occluded";
        wm.MouseMove(ax,ay);
        b.mMenuButton.Update(); b.mStoreButton?.Update();
        b.MouseHitTest(x,y,out var hit,false);
        if ((seed != null && hit.mObject != seed) || (coin != null && hit.mObject != coin) ||
            (a.Verb == "shovel" && hit.mObjectType != GameObjectType.Shovel) ||
            (a.Verb == "cell" && hit.mObjectType != GameObjectType.None && hit.mObjectType != GameObjectType.Plant)) return "occluded";
        wm.MouseDown(ax,ay,1);
        wm.MouseUp(ax,ay,1);
        return "dispatched"; // a click, not a guarantee that the game accepted the action
    }
}
#endif
