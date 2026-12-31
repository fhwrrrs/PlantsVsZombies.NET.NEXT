using System;
using System.Collections.Generic;
using System.Text.Json;
using Lawn;
using Lawn.MachineControl;
// Test-only doubles for exact production roster implementation. No game state
// mutation in the projection. Actual screen/graphics proof requires a real game.
namespace Lawn {
 public enum GameMode {Other,SurvivalEndlessStage3,SurvivalEndlessStage4,SurvivalEndlessStage5}
 public enum GameScenes {Menu,LevelIntro,Playing}
 public enum SeedChooserState {Normal,ViewLawn}
 public class Zombie {public bool mDead,mVisible=true; public int mFromWave=-2,mZombieType;}
 public static class GameConstants {public const int ZOMBIE_WAVE_CUTSCENE=-2;}
 public class CutScene {public bool mPlacedZombies=true,mSeedChoosing=true;}
 public class Challenge {public int mSurvivalStage;}
 public enum SeedType {Imitater=48,SeedsInChooserCount=49}
 public enum ChosenSeedState {SEED_IN_BANK,Other}
 public class SeedBank {public int mNumPackets=1;}
 public class ChosenSeed {public ChosenSeedState mSeedState;public SeedType mSeedType,mImitaterType;public int mSeedIndexInBank;}
 public class Board {
   public int mCurrentWave,mLevel;public bool mPaused;public SeedBank mSeedBank=new();
   public CutScene mCutScene=new();public Challenge mChallenge=new();
   public List<Zombie> mZombies=new();
 }
 public class SeedChooser {public ChosenSeed[] mChosenSeeds=new ChosenSeed[49];public Board mBoard; public bool mMouseVisible=true,mDisabled;public SeedChooserState mChooseState;}
 public class LawnApp {
   public Board mBoard=new();public GameMode mGameMode=GameMode.SurvivalEndlessStage4;public GameScenes mGameScene=GameScenes.LevelIntro;
   public object mPlayerInfo=new();public bool mEasyPlantingCheat,mTodCheatKeys;public int dialogs;public SeedChooser mSeedChooserScreen;
   public LawnApp(){mSeedChooserScreen=new(){mBoard=mBoard};}
   public int GetDialogCount()=>dialogs;
 }
}
namespace Lawn.MachineControl {internal static class DeckControl {internal static object Request(LawnApp app,string command,bool boundPick=false)=>new {ok=true,command,boundPick};} internal static class Protocol {internal static object Error(string e)=>new {ok=false,error=e};}}
class Program {
 static void A(bool b){if(!b)throw new Exception("assertion failed");}
 static JsonElement J(object x)=>JsonSerializer.SerializeToElement(x);
 static void Main(){
   var a=new LawnApp();var api=new DeckRoster();
   a.mBoard.mZombies.AddRange(new[]{new Zombie{mZombieType=4},new Zombie{mZombieType=32},new Zombie{mZombieType=10}});
   var r=J(api.Request(a,"deckroster"));A(r.GetProperty("ok").GetBoolean());
   string s=r.GetProperty("types").GetString();A(s.Length==33&&s[4]=='1'&&s[32]=='1'&&s[7]=='0'&&s[12]=='0'&&s[16]=='0'&&s[23]=='0');
   A(s[1]=='?'&&s[10]=='?'&&s[13]=='?'&&s[19]=='?'&&s[24]=='?');
   long t=r.GetProperty("ticket").GetInt64();
   A(J(api.Request(a,"deckroster action "+t+" deckpick 4")).GetProperty("command").GetString()=="deckpick 4");
   A(J(api.Request(a,"deckroster action "+t+" deckpick 4")).GetProperty("boundPick").GetBoolean());
   A(!J(api.Request(a,"deckroster action "+t+" deckstate")).GetProperty("boundPick").GetBoolean());
   var seedBank=a.mBoard.mSeedBank;a.mBoard.mSeedBank=null;
   A(!J(api.Request(a,"deckroster action "+t+" deckstate")).GetProperty("ok").GetBoolean());a.mBoard.mSeedBank=seedBank;
   A(!J(api.Request(a,"deckroster action "+(t+1)+" deckpick 4")).GetProperty("ok").GetBoolean());
   A(!J(api.Request(a,"deckroster action "+t+" arbitrary 4")).GetProperty("ok").GetBoolean());
   a.mSeedChooserScreen.mChosenSeeds[0]=new ChosenSeed{mSeedType=(SeedType)4};
   A(!J(api.Request(a,"deckroster action "+t+" deckstart 1 5")).GetProperty("ok").GetBoolean());
   A(J(api.Request(a,"deckroster action "+t+" deckstart 1 4")).GetProperty("command").GetString()=="deckstart");
   a.mBoard.mChallenge.mSurvivalStage++;
   A(!J(api.Request(a,"deckroster action "+t+" deckremove 1")).GetProperty("ok").GetBoolean());
   a.mBoard.mChallenge.mSurvivalStage--;

   a.mGameScene=GameScenes.Playing;A(J(api.Request(a,"deckroster verify "+t)).GetProperty("ok").GetBoolean());
   A(!J(api.Request(a,"deckroster")).GetProperty("ok").GetBoolean());
   a.mBoard.mChallenge.mSurvivalStage++;A(!J(api.Request(a,"deckroster verify "+t)).GetProperty("ok").GetBoolean());
   a.mBoard.mChallenge.mSurvivalStage--;a.mBoard.mCurrentWave=1;A(!J(api.Request(a,"deckroster verify "+t)).GetProperty("ok").GetBoolean());
   a.mBoard.mCurrentWave=0;a.mGameScene=GameScenes.LevelIntro;
   a.mSeedChooserScreen.mChooseState=SeedChooserState.ViewLawn;
   A(!J(api.Request(a,"deckroster")).GetProperty("ok").GetBoolean());a.mSeedChooserScreen.mChooseState=SeedChooserState.Normal;
   a.mBoard.mZombies[0].mVisible=false;A(DeckRoster.BuildState(a.mBoard.mZombies)==null);
   a.mBoard.mZombies[0].mVisible=true;a.mBoard.mZombies[0].mFromWave=1;A(DeckRoster.BuildState(a.mBoard.mZombies)==null);
   a.mBoard.mZombies[0].mFromWave=-2;a.mBoard.mZombies[0].mDead=true;A(DeckRoster.BuildState(a.mBoard.mZombies)==null);
   a.mBoard.mZombies[0].mDead=false;a.mBoard.mCutScene.mPlacedZombies=false;A(!J(api.Request(a,"deckroster")).GetProperty("ok").GetBoolean());
   a.mBoard.mCutScene.mPlacedZombies=true;a.dialogs=1;A(!J(api.Request(a,"deckroster")).GetProperty("ok").GetBoolean());
   a.dialogs=0;a.mGameMode=GameMode.Other;A(!J(api.Request(a,"deckroster")).GetProperty("ok").GetBoolean());
   a.mGameMode=GameMode.SurvivalEndlessStage4;a.mBoard=new Board();a.mGameScene=GameScenes.Playing;
   A(!J(api.Request(a,"deckroster verify "+t)).GetProperty("ok").GetBoolean());
   var roof=new LawnApp{mGameMode=GameMode.SurvivalEndlessStage5};
   roof.mBoard.mZombies.Add(new Zombie{mZombieType=20});
   var roofApi=new DeckRoster();var roofResult=J(roofApi.Request(roof,"deckroster"));
   A(roofResult.GetProperty("ok").GetBoolean()&&roofResult.GetProperty("types").GetString()[20]=='1');
   long rt=roofResult.GetProperty("ticket").GetInt64();roof.mGameMode=GameMode.SurvivalEndlessStage3;
   A(!J(roofApi.Request(roof,"deckroster action "+rt+" deckstate")).GetProperty("ok").GetBoolean());
   var fresh=new Zombie{mZombieType=2};var old=new Zombie{mZombieType=32,mFromWave=19,mVisible=false};
   var mixed=new[]{fresh,old};A(DeckRoster.BuildState(mixed)==null);
   A(DeckRoster.BuildState(mixed,true)==DeckRoster.BuildState(new[]{fresh}));
   A(DeckRoster.BuildState(new[]{old},true)==null);
   A(DeckRoster.BuildState(new[]{new Zombie{mZombieType=2,mVisible=false},old},true)==null);
   A(DeckRoster.BuildState(new[]{new Zombie{mZombieType=2,mDead=true},old},true)==null);
   A(DeckRoster.BuildState(Array.Empty<Zombie>())==null);
   A(DeckRoster.BuildState(new[]{new Zombie{mZombieType=-1}})==null);
   Console.WriteLine("PASS native-preview projection contract; unknown, occlusion, provenance binding and read-only scope");
 }
}
