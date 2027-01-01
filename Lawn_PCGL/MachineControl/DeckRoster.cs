#if PVZ_MACHINE_CONTROL
using System;
using System.Globalization;
using System.Linq;

namespace Lawn.MachineControl;

// Read only the native street-preview entities made for the player, never
// mZombieAllowed/mZombiesInWave or the random generator. The source UI does
// omit types (flag/Yeti/bobsled) and may show a synthetic ducky in pool.
internal sealed class DeckRoster
{
    internal const int TypeCount=33, MaxPreviewObjects=128;
    private long serial;
    private Board ticketBoard;
    private int ticketStage,ticketLevel;
    private GameMode ticketMode;
    private BackgroundType ticketBackground;
    internal void Invalidate(){ticketBoard=null;}
    // Negative evidence is valid only for these native-preview representatives:
    // they are neither omitted by PlaceStreetZombies nor computed companions.
    // Others are UNKNOWN rather than pretending the UI is a complete spawn table.
    private static readonly int[] KnownAbsenceTypes={0,2,3,4,5,6,7,8,11,12,14,15,16,17,18,20,21,22,23,32};

    internal static string BuildState(System.Collections.Generic.IEnumerable<Zombie> entities,bool sameBoardRepick=false)
    {
        var state=new char[TypeCount];Array.Fill(state,'?');
        foreach(int i in KnownAbsenceTypes)state[i]='0';
        int inspected=0,count=0;
        foreach(Zombie z in entities)
        {
            if(++inspected>MaxPreviewObjects)return null;
            if(z==null)return null;
            // Only the dedicated verified survival continuation may contain live
            // previous-wave entities alongside a complete fresh street preview.
            // Do not read their types or visibility; never report them as preview.
            if(sameBoardRepick&&z.mFromWave>=0)continue;
            if(z.mDead){if(z.mFromWave==GameConstants.ZOMBIE_WAVE_CUTSCENE)return null;continue;}
            // A partially hidden/non-preview table does not justify any negative
            // inference. No hidden type is read or returned, even on failure.
            if(!z.mVisible||z.mFromWave!=GameConstants.ZOMBIE_WAVE_CUTSCENE)return null;
            int type=(int)z.mZombieType;
            if(type<0||type>=TypeCount)return null;
            count++;
            // A native synthetic ducky marker is not real spawn evidence. Secret
            // and omitted types also remain unknown, even if a special mode
            // were to present an unexpected object.
            if(type is 1 or 10 or 13 or 19)continue;
            state[type]='1';
        }
        return count>0?new string(state):null;
    }

    // Narrow initial scope: ordinary seed chooser in native pool/fog/roof survival
    // endless. Its standard cutscene has exactly one or more preview objects
    // for each displayed scheduled type, with the exceptions above.
    private static bool Eligible(LawnApp a)=>a!=null&&
        (a.mGameMode is GameMode.SurvivalEndlessStage3 or GameMode.SurvivalEndlessStage4 or GameMode.SurvivalEndlessStage5)&&
        a.mBoard is {mChallenge:not null,mCutScene:not null}&&
        a.mPlayerInfo!=null&&!a.mEasyPlantingCheat&&!a.mTodCheatKeys;

    internal bool Matches(LawnApp app,long token)=>Eligible(app)&&token>0&&token==serial&&
        ReferenceEquals(ticketBoard,app.mBoard)&&ticketStage==app.mBoard.mChallenge.mSurvivalStage&&
        ticketLevel==app.mBoard.mLevel&&ticketMode==app.mGameMode&&ticketBackground==app.mBoard.mBackground;

    internal object Request(LawnApp app,string command,bool sameBoardRepick=false)
    {
        string[] a=command.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        if(a.Length==3&&a[0]=="deckroster"&&a[1]=="verify"&&
            long.TryParse(a[2],NumberStyles.None,CultureInfo.InvariantCulture,out long token))
        {
            return Matches(app,token)&&app.mGameScene==GameScenes.Playing&&app.mBoard.mCurrentWave==0
                ?new {ok=true,result="bound",ticket=token}:Protocol.Error("roster-binding-unavailable");
        }
        // Bind EVERY selection operation to the original chooser before
        // running the same ordinary native deck command on the game thread.
        if(a.Length>=4&&a[0]=="deckroster"&&a[1]=="action")
        {
            if(!long.TryParse(a[2],NumberStyles.None,CultureInfo.InvariantCulture,out long actionTicket))
                return Protocol.Error("invalid-roster-ticket");
            if(!Matches(app,actionTicket)||app.mGameScene!=GameScenes.LevelIntro||app.mBoard.mCurrentWave!=0||
                app.mSeedChooserScreen==null||app.mBoard.mSeedBank==null||!ReferenceEquals(app.mSeedChooserScreen.mBoard,app.mBoard)||
                !app.mBoard.mCutScene.mSeedChoosing||!app.mBoard.mCutScene.mPlacedZombies)
                return Protocol.Error("roster-binding-unavailable");
            // Final Play is atomic with the requested order, so an intervening
            // human or other script cannot accidentally start a different deck.
            if(a[3]=="deckstart")
            {
                if(a.Length<5||!int.TryParse(a[4],NumberStyles.None,CultureInfo.InvariantCulture,out int count)||
                    count<1||count>10||count!=app.mBoard.mSeedBank.mNumPackets||a.Length!=count+5)
                    return Protocol.Error("invalid-bound-deck-start");
                int[] desired=new int[count];
                for(int i=0;i<count;i++)if(!int.TryParse(a[i+5],NumberStyles.None,CultureInfo.InvariantCulture,out desired[i])||
                    desired[i]<0||desired[i]>87)return Protocol.Error("invalid-bound-deck-start");
                var selected=app.mSeedChooserScreen.mChosenSeeds.Take((int)SeedType.SeedsInChooserCount)
                    .Where(s=>s!=null&&s.mSeedState==ChosenSeedState.SEED_IN_BANK).OrderBy(s=>s.mSeedIndexInBank).ToArray();
                if(selected.Length!=count||selected.Where((s,i)=>s.mSeedIndexInBank!=i).Any()||
                    !selected.Select(s=>s.mSeedType==SeedType.Imitater?48+(int)s.mImitaterType:(int)s.mSeedType).SequenceEqual(desired))
                    return Protocol.Error("native-deck-changed");
                return DeckControl.Request(app,"deckstart");
            }
            bool valid=(a.Length==4&&a[3]=="deckstate")||
                (a.Length==5&&(a[3]=="deckpick"||a[3]=="deckremove"));
            if(!valid)return Protocol.Error("invalid-bound-deck-command");
            return DeckControl.Request(app,string.Join(" ",a,3,a.Length-3),boundPick:a[3]=="deckpick");
        }
        if(a.Length!=1||a[0]!="deckroster")return Protocol.Error("invalid-roster-command");
        if(app==null||app.mGameScene!=GameScenes.LevelIntro||app.mSeedChooserScreen==null)
            return Protocol.Error("roster-not-ready");
        if(!Eligible(app))return Protocol.Error("roster-unsupported-mode");
        var b=app.mBoard;var chooser=app.mSeedChooserScreen;
        if(chooser==null||!ReferenceEquals(chooser.mBoard,b)||b.mCurrentWave!=0||b.mPaused||
            !b.mCutScene.mPlacedZombies||!b.mCutScene.mSeedChoosing||
            chooser.mChooseState!=SeedChooserState.Normal||!chooser.mMouseVisible||chooser.mDisabled||
            app.GetDialogCount()!=0)
            return Protocol.Error("roster-not-ready");
        string state=BuildState(b.mZombies,sameBoardRepick);
        if(state==null)return Protocol.Error("roster-unavailable");
        if(serial==long.MaxValue)return Protocol.Error("roster-ticket-exhausted");
        ticketBoard=b;ticketStage=b.mChallenge.mSurvivalStage;ticketLevel=b.mLevel;ticketMode=app.mGameMode;ticketBackground=b.mBackground;
        return new {ok=true,source="native-street-preview",ticket=++serial,types=state,fieldScene=b.mBackground switch {BackgroundType.Num1Day=>0,BackgroundType.Num2Night=>1,BackgroundType.Num3Pool=>2,BackgroundType.Num4Fog=>3,BackgroundType.Num5Roof=>4,_=>-1}};
    }
}
#endif
