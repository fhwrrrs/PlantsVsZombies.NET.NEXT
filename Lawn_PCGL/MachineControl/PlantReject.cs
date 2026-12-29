#if PVZ_MACHINE_CONTROL
using System;
using System.Collections.Generic;
using Sexy;

namespace Lawn.MachineControl;

// Explicit demand-only, same-board observation. No action/seed/RNG changes.
// The table contains only selected visible ordinary card base types and cells
// that are demonstrably unobscured. Unknown never means an empty/legal cell.
internal static class PlantReject
{
    internal const int MaxTypes=10, MaxNativeObjects=512;
    private const string Codes="0123456789ABCD";
    internal sealed record Row(int type,string cells);
    internal sealed record Table(bool available,Row[] rows);
    private static readonly Table Unknown=new(false,Array.Empty<Row>());

    internal static int Code(PlantingReason reason)=>reason switch {
        PlantingReason.Ok=>0,PlantingReason.NotHere=>1,PlantingReason.OnlyOnGraves=>2,
        PlantingReason.OnlyInPool=>3,PlantingReason.OnlyOnGround=>4,PlantingReason.NeedsPot=>5,
        PlantingReason.NotOnArt=>6,PlantingReason.NotPassedLine=>7,PlantingReason.NeedsUpgrade=>8,
        PlantingReason.NotOnGrave=>9,PlantingReason.NotOnCrater=>10,PlantingReason.NotOnWater=>11,
        PlantingReason.NeedsGround=>12,PlantingReason.NeedsSleeping=>13,_=>-1
    };

    internal static Table Capture(LawnApp app,int? onlyType=null)=>CaptureCore(app,onlyType,false);
#if PVZ_AVZ_PRIVATE_COMPAT
    // Separate demand-only reader. The same ordinary qualification and native
    // selected-card/occupancy limits remain in force; only fog column masking
    // follows the explicitly authorized, held private RemoveFog view.
    internal static Table CapturePrivateFogless(LawnApp app)=>
        GameBridge.PrivateFoglessHeldRejectAllowed(app)?CaptureCore(app,null,true):Unknown;
#endif
    private static Table CaptureCore(LawnApp app,int? onlyType,bool privateFogless)
    {
        if(app==null||app.mGameScene!=GameScenes.Playing||app.mEasyPlantingCheat||app.mTodCheatKeys||
            app.mPlayerInfo==null||app.IsStormyNightLevel()||app.mGameMode==GameMode.ChallengeInvisighoul||
            app.mGameMode==GameMode.Intro||app.IsWallnutBowlingLevel()||
            !(app.IsAdventureMode()||app.IsQuickPlayMode()||app.IsSurvivalMode()))return Unknown;
        Board b=app.mBoard;
        if(b==null||b.mPaused||b.mTimeStopCounter!=0||!b.CanInteractWithBoardButtons()||b.HasLevelAwardDropped()||
            b.mSeedBank==null||!b.mSeedBank.mVisible||b.mCursorObject==null||b.HasConveyorBeltSeedBank()||
            b.mChallenge==null||b.mPlants==null||b.mGridItems==null||b.mSeedBank.mSeedPackets==null||
            b.mPlants.Count+(long)b.mGridItems.Count>MaxNativeObjects)return Unknown;
        int rows=b.StageHas6Rows()?6:5, cols=Constants.GRIDSIZEX;
        if(cols!=9)return Unknown;
        int count=b.mSeedBank.mNumPackets;
        if(count<0||count>MaxTypes||count>b.mSeedBank.mSeedPackets.Length)return Unknown;

        // A non-rendered live occupancy would be a hidden obstacle. Decline
        // this table globally, never identify a hidden object's cell by where
        // the query returns unavailable.
        foreach(var p in b.mPlants)
            if(p==null||(!p.NotOnGround()&&(!p.mVisible||p.mPlantHealth<=0)))return Unknown;
        foreach(var item in b.mGridItems)
            if(item==null||(!item.mDead&&(item.mGridItemType==GridItemType.ScaryPot||
                item.mGridItemType==GridItemType.Crater&&item.mGridItemCounter<=0)))return Unknown;

        var wanted=new SortedSet<int>();
        for(int i=0;i<count;i++)
        {
            var p=b.mSeedBank.mSeedPackets[i];
            if(p==null)return Unknown;
            if(p.mPacketType==SeedType.None)continue;
            if(!p.mVisible)return Unknown;
            // Native plant legality is independent of cooldown/affordability;
            // these selected cards are the only types we may query at all.
            int kind=(int)p.mPacketType;
            if(p.mPacketType==SeedType.Imitater)
            {
                kind=(int)p.mImitaterType;
                if(kind<0||kind>=40)continue;
            }
            if(kind>=0&&kind<48&&(!onlyType.HasValue||kind==onlyType.Value))wanted.Add(kind);
        }
        if(wanted.Count==0)return Unknown;
        bool[] clear=OrdinaryGridVisibility.CaptureColumns(app,b);
        if(privateFogless)Array.Fill(clear,true);
        var result=new List<Row>(wanted.Count);
        foreach(int kind in wanted)
        {
            char[] cells=new char[rows*cols];Array.Fill(cells,'?');
            for(int row=0;row<rows;row++)
                for(int col=0;col<cols;col++)
                {
                    if(!OrdinaryGridVisibility.EntireCellVisible(clear,row,col,rows)||
                        kind==(int)SeedType.Cobcannon&&col+1<cols&&!OrdinaryGridVisibility.EntireCellVisible(clear,row,col+1,rows))continue;
                    // Verified read-only rule: CanPlantAt reads challenge,
                    // terrain, current same-cell occupancy, grid items and
                    // ordinary upgrade prerequisite. Never calls plant action.
                    int code=Code(b.CanPlantAt(col,row,(SeedType)kind));
                    if(code>=0)cells[row*cols+col]=Codes[code];
                }
            result.Add(new Row(kind,new string(cells)));
        }
        return new Table(true,result.ToArray());
    }
}
#endif
