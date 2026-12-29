#if PVZ_MACHINE_CONTROL
using System;
using System.Collections.Generic;
using System.Linq;
using Sexy;

namespace Lawn.MachineControl;

// Ordinary-play counterpart of AvZ1's ice_filler. Uses only the same seed and
// cell click path as the player. Never edits plant timers, cards, or resources.
internal sealed class IceControl
{
    private const int NormalIce = (int)SeedType.Iceshroom;
    private const int ImitaterIce = 48 + (int)SeedType.Iceshroom;
    private const int CoffeeSeed = (int)SeedType.InstantCoffee;
    private Board board;
    private (int Row, int Col)[] cells = Array.Empty<(int, int)>();
    private int[] seedOrder = { NormalIce, ImitaterIce };
    private bool paused;
    private int lastFillTick = -1;
    internal bool Started => board != null;
    internal bool Paused => paused;

    private static bool Active(LawnApp app) =>
        app is { mBoard: { mPaused: false, mTimeStopCounter: 0, mSeedBank: not null,
               mCursorObject: not null } b, mGameScene: GameScenes.Playing, mEasyPlantingCheat: false } &&
        b.CanInteractWithBoardButtons() && !b.HasLevelAwardDropped() &&
        (app.IsAdventureMode() || app.IsQuickPlayMode() || app.IsSurvivalMode());

    private static bool Eligible(LawnApp app) =>
        Active(app) && !app.mBoard.StageIsNight() && !app.mBoard.HasConveyorBeltSeedBank();

    internal string Start(LawnApp app, IEnumerable<(int Row, int Col)> tiles)
    {
        if (!Eligible(app)) return "ice-storage-unavailable";
        // Refuse invalid or repeated locations rather than silently reordering.
        if (tiles == null) return "invalid-ice-storage";
        var proposed = tiles.Take(55).ToArray();
        int rows = app.mBoard.StageHas6Rows() ? 6 : 5;
        if (proposed.Length == 0 || proposed.Length > 54 || proposed.Any(p =>
            p.Row < 1 || p.Row > rows || p.Col < 1 || p.Col > Constants.GRIDSIZEX) ||
            proposed.Distinct().Count() != proposed.Length)
            return "invalid-ice-storage";
        board = app.mBoard;
        cells = proposed;
        paused = false;
        lastFillTick = -1;
        return "ice-started";
    }

    internal void Clear()
    {
        board = null;
        cells = Array.Empty<(int,int)>();
        paused = false;
        lastFillTick = -1;
        seedOrder = new [] { NormalIce, ImitaterIce };
    }

    internal string Pause()
    {
        if (!Started) return "ice-not-started";
        paused = true;
        return "ice-paused";
    }

    internal string Resume()
    {
        if (!Started) return "ice-not-started";
        paused = false;
        return "ice-resumed";
    }

    internal string ResetSeedOrder(IEnumerable<int> order)
    {
        if (order == null) return "invalid-ice-seed-order";
        int[] proposal = order.Take(3).ToArray();
        if (proposal.Length is < 1 or > 2 ||
            proposal.Any(s => s != NormalIce && s != ImitaterIce) ||
            proposal.Distinct().Count() != proposal.Length)
            return "invalid-ice-seed-order";
        seedOrder = proposal;
        return "ice-seed-order-set";
    }

    private string Check(LawnApp app)
    {
        if (!Started) return "ice-not-started";
        if (!ReferenceEquals(board, app?.mBoard))
        {
            Clear();
            return "ice-board-changed";
        }
        if (!Eligible(app)) return "ice-storage-unavailable";
        if (paused) return "ice-paused";
        if (board.mCursorObject.mCursorType != CursorType.Normal) return "cursor-busy";
        return null;
    }

    private bool Ready(int seed)
    {
        // Do not use board writes or guessed cooldown values. CanPickUp accounts for
        // actual seed bank, affordability, availability, and normal restrictions.
        foreach (SeedPacket p in board.mSeedBank.mSeedPackets.Take(board.mSeedBank.mNumPackets))
        {
            int type = p.mPacketType == SeedType.Imitater ? 48 + (int)p.mImitaterType : (int)p.mPacketType;
            if (type == seed && p.CanPickUp()) return true;
        }
        return false;
    }

    private PlantsOnLawn At((int Row, int Col) cell)
    {
        PlantsOnLawn at = default;
        board.GetPlantsOnLawn(cell.Col - 1, cell.Row - 1, ref at);
        return at;
    }

    internal string Step(LawnApp app, Func<WaveControl.Card,string> plant)
    {
        string unavailable = Check(app);
        if (unavailable != null) return unavailable;
        if (lastFillTick == board.mMainCounter) return "ice-fill-checked";
        lastFillTick = board.mMainCounter;

        int seed = -1;
        foreach (int candidate in seedOrder)
            if (Ready(candidate)) { seed = candidate; break; }
        if (seed < 0) return "ice-seed-not-ready";

        // Prefer the earliest configured tile; illegal soil or occupied tile is not
        // emptied or worked around by changing the plants / seed bank.
        foreach (var cell in cells)
        {
            PlantsOnLawn at = At(cell);
            // A morphing imitater counts as normal plant occupancy too.
            if (at.mNormalPlant != null || at.mFlyingPlant != null) continue;
            if (board.CanPlantAt(cell.Col - 1, cell.Row - 1, SeedType.Iceshroom) != PlantingReason.Ok) continue;
            return plant(new WaveControl.Card(seed, cell.Row, cell.Col));
        }
        return "ice-storage-no-free-cell";
    }

    internal string Coffee(LawnApp app, Func<WaveControl.Card,string> plant)
    {
        string unavailable = Check(app);
        if (unavailable != null) return unavailable;
        if (!Ready(CoffeeSeed)) return "coffee-not-ready";
        // Use reverse priority and only actual visible dormant ice. Do not wake
        // a replacement mushroom, an imitater still morphing, or an ice already
        // marked by a coffee bean. The game's own legality check applies as well.
        for (int i = cells.Length - 1; i >= 0; i--)
        {
            var cell = cells[i];
            PlantsOnLawn at = At(cell);
            if (at.mNormalPlant is not {mSeedType: SeedType.Iceshroom,
                mDead: false, mVisible: true, mIsAsleep: true, mWakeUpCounter: 0,
                mSquished: false, mOnBungeeState: PlantOnBungeeState.NotOnBungee} ||
                at.mFlyingPlant != null)
                continue;
            if (board.CanPlantAt(cell.Col - 1, cell.Row - 1, SeedType.InstantCoffee) != PlantingReason.Ok) continue;
            return plant(new WaveControl.Card(CoffeeSeed, cell.Row, cell.Col));
        }
        return "ice-not-asleep";
    }
}
#endif
