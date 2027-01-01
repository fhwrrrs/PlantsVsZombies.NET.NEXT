using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Reflection;
using System.Diagnostics;
using System.Text.Json;
using Lawn;
using Sexy;
using Microsoft.Xna.Framework;

// Test-only generator/observer. Creation constructs a fresh high-end preformed
// checkpoint; play loads its isolated copy then only observes native behavior.
// Formation data independently transcribed from the author's public FE array
// code (TemporalShards, 11217f6d6be5396e361edb6ac92584f47ee06297),
// decoded using the documented rfc1437 format. No author code is executed.
class FogCobless : Sexy.Main {
    const int InitialSun=5000;
    static readonly int[][] MainTypes={
        new[]{44,42,44,10,10}, new[]{37,42,44,10,10},
        new[]{41,41,41,41,42,42}, new[]{41,41,41,44,42,42},
        new[]{37,42,44,10,10}, new[]{44,42,44,10,10}};
    static readonly (int r,int c)[] LadderCells={(2,2),(2,3),(5,2),(5,3)};
    static readonly (int r,int c)[] PermanentShells={(1,1),(1,2),(1,3),(2,1),(2,2),(2,3),(3,5),(3,6),(4,5),(4,6),(5,1),(5,2),(5,3),(6,1),(6,2),(6,3)};
    static readonly (int r,int c)[] TempShells={(1,4),(2,4),(5,4),(6,4)};
    bool fullRound,originalPreflight,originalPlay,originalAuthor,preflightReported,playEntryReported,playW1Reported,make,named,opened,written,loaded,planned,readyProof,lateReady,terminalReported,continuePressed;
    Board loadedBoard;
    string kind,root; long next;
    int pickedSeed=-1, previous=-1, peak=0, lastTick=-1;
    bool hasBalloon;
    readonly Stopwatch watch=Stopwatch.StartNew();
    readonly HashSet<Zombie> seenZ=new();
    readonly Dictionary<Plant,(int row,int col,int type)> previousPlants=new();
    readonly HashSet<Plant> newPlants=new();
    readonly List<int> freezeEvents=new();
    readonly HashSet<(int,int)> craterCells=new();
    int wave20Tick=-1;
    int priorFrozen=0;
    long lostReportedAt=-1;
    static void Main(string[] args){
        if(args.Length!=3||!(args[0]=="create"||args[0]=="play"||args[0]=="create-ready"||args[0]=="play-ready"||args[0]=="create-late"||args[0]=="play-late"||args[0]=="run-full"||args[0]=="run-original-preflight"||args[0]=="run-original-play-preflight"||args[0]=="run-original-author-round")||!(args[1]=="slow"||args[1]=="variable"||args[1]=="top"||args[1]=="fast"))throw new ArgumentException();
        var root=Path.GetFullPath(args[2]);var prefix=Path.TrimEndingDirectorySeparator(Path.GetFullPath(Path.GetTempPath()))+Path.DirectorySeparatorChar;
        if(!root.StartsWith(prefix+"pvz-fogcobless2000-",StringComparison.Ordinal)||Path.GetFileName(root)!="isolated")throw new ArgumentException("fresh dedicated QA temp root only");
        bool readyProof=args[0].EndsWith("-ready",StringComparison.Ordinal);
        bool fullRound=args[0]=="run-full";
        bool originalAuthor=args[0]=="run-original-author-round";
        bool originalPlay=args[0]=="run-original-play-preflight"||originalAuthor;
        bool originalPreflight=args[0]=="run-original-preflight"||originalPlay;
        if(originalPreflight&&(!root.StartsWith(prefix+(originalAuthor?"pvz-fogcobless2000-original-author-":originalPlay?"pvz-fogcobless2000-original-play-preflight-":"pvz-fogcobless2000-original-preflight-"),StringComparison.Ordinal)||
            args[1]!="slow"||Environment.GetEnvironmentVariable(originalAuthor?"PVZ_FE_ORIGINAL_AUTHOR_VM_QA":originalPlay?"PVZ_FE_ORIGINAL_PLAY_PREFLIGHT_QA":"PVZ_FE_ORIGINAL_PREFLIGHT_QA")!="1"))
            throw new ArgumentException("original preflight requires a fresh dedicated slow fixture opt-in");
        if(fullRound&&(!root.StartsWith(prefix+"pvz-fogcobless2000-full-",StringComparison.Ordinal)||Environment.GetEnvironmentVariable("PVZ_FE_FULL_ROUND_QA")!="1"))throw new ArgumentException("full-round fresh declared QA opt-in required");
        bool lateReady=args[0].EndsWith("-late",StringComparison.Ordinal)||fullRound||originalAuthor;
        if(lateReady&&!fullRound&&!originalAuthor&&!root.StartsWith(prefix+"pvz-fogcobless2000-late-",StringComparison.Ordinal))throw new ArgumentException("late-ready four-way fixture requires its dedicated root");
        if(readyProof&&(!root.StartsWith(prefix+"pvz-fogcobless2000-ready-",StringComparison.Ordinal)||args[1]!="slow"))throw new ArgumentException("short proof only, dedicated fresh slow fixture");
        bool make=args[0].StartsWith("create",StringComparison.Ordinal)||fullRound||originalPreflight;
        if(make ? Directory.Exists(root) : !File.Exists(Path.Combine(root,"qa-generated-fe-"+args[1]+(readyProof?"-ready":lateReady?"-late":""))))throw new Exception("missing or invalid isolated checkpoint");
        using var g=new FogCobless {make=make,kind=args[1],root=root,readyProof=readyProof,lateReady=lateReady,fullRound=fullRound,originalPreflight=originalPreflight,originalPlay=originalPlay,originalAuthor=originalAuthor};
        g.mGameConfig=new LawnGameConfig{mIronpythonEnabled=false,mStoragePath=root};
        if(originalPlay||fullRound){
            // This isolated PCGL driver constructs its own config; unlike the
            // Vulkan release loader it does not auto-fallback from OS locale.
            // Pick a real installed GL locale instead of changing game resources.
            var content=Path.Combine(Directory.GetCurrentDirectory(),"Content");
            string requested=System.Globalization.CultureInfo.CurrentCulture.TwoLetterISOLanguageName;
            if(requested=="zh")requested="zh_cn";
            bool Installed(string locale)=>File.Exists(Path.Combine(content,"LawnStrings_"+locale+".txt")) &&
                (File.Exists(Path.Combine(content,"images","480x800",locale,"pvz_logo.png")) ||
                 File.Exists(Path.Combine(content,"images","480x800",locale,"pvz_logo.xnb")));
            var locale=new[]{requested,"en","fr","de","es","it","zh_cn"}.Distinct().FirstOrDefault(x=>
                Enum.TryParse<Constants.LanguageIndex>(x,out _)&&Installed(x));
            if(locale==null)throw new InvalidDataException("author VM fixture requires an installed localized GL resource pack");
            g.mGameConfig.mLocale=Enum.Parse<Constants.LanguageIndex>(locale);
            Report("AUTHOR_VM_LOCALE",new{requested,installed=locale,contentRoot=content});
        }
        var br=typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.GameBridge",true);
        if(!(bool)br.GetMethod(fullRound||originalPreflight?"StartPrivateAvzV2":"StartV2",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,fullRound||originalPreflight?new object[]{root}:null))throw new Exception("parent pipes required");
        if(originalPreflight&&!(bool)br.GetMethod("EnablePrivateScenarioForFixture",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,null))
            throw new Exception("private original chooser scenario was not authorized");
        g.Run();
    }
    static string Classify(bool[] a){
        if(a[32]&&a[23])return "slow";
        if(a[32]&&!a[23]&&!(a[12]&&(a[7]||a[4])))return "variable";
        if(!a[32]&&!a[23]&&a[12]&&(a[7]||a[4]))return "fast";
        if(!a[32]&&!a[23]&&!a[7]&&!a[4]&&!a[12])return "top";
        return "other";
    }
    static void Click(LawnApp a,int x,int y){var p=a.mScreenScales.InvMapTouch(new CGPoint(x,y));var m=a.mWidgetManager;m.MouseMove((int)p.x,(int)p.y);m.MouseDown((int)p.x,(int)p.y,1);m.MouseUp((int)p.x,(int)p.y,1);}
    static bool Live(Plant p)=>p!=null&&!p.mDead&&!p.mSquished&&p.mPlantHealth>0;
    static string Roster(Board b)=>string.Join(",",Enumerable.Range(0,b.mZombieAllowed.Length).Where(i=>b.mZombieAllowed[i]).Select(i=>$"{i}:{(ZombieType)i}"));
    static string Types(IEnumerable<Zombie> z)=>string.Join(",",z.GroupBy(x=>x.mZombieType).OrderBy(x=>(int)x.Key).Select(x=>$"{x.Key}:{x.Count()}"));
    static int[] Deck(string mode,bool balloon)=>new[]{14,15,30,10,2,20,17}.Concat(mode switch {
        "slow" or "variable"=>new[]{16,63,balloon?27:8},
        "fast"=>new[]{16,21,balloon?27:8},
        "top"=>new[]{21,62,balloon?27:8},_=>throw new ArgumentException()}).ToArray();
    static int[] ActualDeck(Board b)=>b.mSeedBank.mSeedPackets.Take(b.mSeedBank.mNumPackets).Select(p=>p.mPacketType==SeedType.Imitater?48+(int)p.mImitaterType:(int)p.mPacketType).ToArray();
    static void Report(string tag, object value)=>Console.WriteLine("FOGLESSQA "+tag+" "+JsonSerializer.Serialize(value));
    static object[] PlantRows(Board b)=>b.mPlants.Where(Live).OrderBy(p=>p.mRow).ThenBy(p=>p.mPlantCol).ThenBy(p=>p.mSeedType).Select(p=>(object)new {row=p.mRow+1,col=p.mPlantCol+1,type=(int)p.mSeedType,imitator=(int)p.mImitaterType,hp=p.mPlantHealth,asleep=p.mIsAsleep}).ToArray();
    static string[] Ladders(Board b)=>b.mGridItems.Where(g=>!g.mDead&&g.mGridItemType==GridItemType.Ladder).OrderBy(g=>g.mGridY).ThenBy(g=>g.mGridX).Select(g=>$"{g.mGridY+1},{g.mGridX+1}").ToArray();
    static string[] Missing(Board b,bool permanent){
        var result=new List<string>();
        for(int r=1;r<=6;r++)for(int c=1;c<=MainTypes[r-1].Length;c++){
            int t=MainTypes[r-1][c-1];if(permanent&&t==10)continue;
            if(!b.mPlants.Any(p=>Live(p)&&p.mRow==r-1&&p.mPlantCol==c-1&&(int)p.mSeedType==t))result.Add($"{r},{c}:{t}");
        }
        return result.ToArray();
    }
    static int NativeCobs(Board b)=>b.mPlants.Count(p=>Live(p)&&p.mSeedType==SeedType.Cobcannon);
    void VerifyFormation(Board b){
        if(!b.StageHasFog()||!b.StageIsNight()||!b.StageHasPool()||b.mSeedBank.mNumPackets!=10||NativeCobs(b)!=0||Missing(b,false).Length!=0)throw new Exception("wrong FE scene or initial plants");
        int count=b.mPlants.Count(Live);
        if(count!=32+12+20)throw new Exception($"wrong plant count {count}");
        if(!Ladders(b).SequenceEqual(LadderCells.Select(x=>$"{x.r},{x.c}")))throw new Exception("wrong initial ladder arrangement");
        foreach(var (r,c) in PermanentShells.Concat(TempShells)){
            var p=b.mPlants.Single(x=>Live(x)&&x.mRow==r-1&&x.mPlantCol==c-1&&x.mSeedType==SeedType.Pumpkinshell);
            if(p.mPlantHealth!=4000|| (p.mImitaterType==SeedType.Imitater)!=LadderCells.Contains((r,c)))throw new Exception("incorrect initial shell");
        }
        if(b.mPlants.Any(p=>Live(p)&&(p.mIsAsleep||p.mSeedType==SeedType.Lilypad&&p.mRow!=2&&p.mRow!=3)))throw new Exception("invalid night formation");
    }
    // Before the first native cutscene preview, immediately after PreNewGame
    // returns in the same UI update. Never replace the chooser or replay an old
    // preview; no explicit gameplay RNG seeding/restoration, card pick or Play.
    void PrepareOriginalPreflight(LawnApp a,Board b){
        if(!originalPreflight||!make||planned||b==null||a.mGameScene!=GameScenes.LevelIntro||
            a.mSeedChooserScreen==null||!ReferenceEquals(a.mSeedChooserScreen.mBoard,b)||
            b.mCurrentWave!=0||b.mTotalSpawnedWaves!=0||b.mChallenge.mSurvivalStage!=0||
            b.mCutScene.mPlacedZombies||b.mZombies.Any(z=>!z.mDead)||b.mPlants.Any(Live)||
            a.mSeedChooserScreen.mSeedsInBank!=0||a.mSeedChooserScreen.mSeedsInFlight!=0||
            !b.StageHasFog()||!b.StageIsNight()||!b.StageHasPool())
            throw new Exception("original preflight requires untouched native chooser before street preview");
        b.QaPlantAllocationBegin(x => Report("SLOT_EVENT",x));
        b.QaZombieAllocationBegin(x => Report("ZOMBIE_SLOT_EVENT",x));
        int previewCountBefore=b.mZombies.Count(z=>!z.mDead);
        b.mChallenge.mSurvivalStage=99;b.mBoardRandSeed=3;
        // The real native wave picker and its natural RNG calls, not a forced
        // roster, synthetic preview, edited wave table or search by outcome.
        b.InitZombieWaves();
        if(Classify(b.mZombieAllowed)!="slow"||b.mNumWaves!=20||b.GetSurvivalFlagsCompleted()!=198)
            throw new Exception("declared seed3 native stage99 slow roster did not match");
        pickedSeed=3;hasBalloon=b.mZombieAllowed[16];
        // Same fully preexisting authorized formation as the older full-round
        // fixture. Native PreloadResources itself calls PlaceStreetZombies
        // after the correct wave table exists; no duplicate preview is made.
        // Do not issue card operations or run plant battle updates.
        b.mCutScene.PreloadResources();
        for(int r=1;r<=6;r++)for(int c=1;c<=MainTypes[r-1].Length;c++){
            if(r==3||r==4)b.AddPlant(c-1,r-1,SeedType.Lilypad,SeedType.None);
            b.AddPlant(c-1,r-1,(SeedType)MainTypes[r-1][c-1],SeedType.None);
        }
        foreach(var (r,c) in PermanentShells.Concat(TempShells))
            b.AddPlant(c-1,r-1,SeedType.Pumpkinshell,LadderCells.Contains((r,c))?SeedType.Imitater:SeedType.None);
        foreach(var (r,c) in LadderCells)b.AddALadder(c-1,r-1);
        b.mSunMoney=InitialSun;
        planned=true;
        Report("PREFLIGHT_PLAN",new{kind,seed=pickedSeed,stage=b.mChallenge.mSurvivalStage,sun=b.mSunMoney,
            roster=Roster(b),beforePreview=true,previewCountBefore,previewCountAfter=b.mZombies.Count(z=>!z.mDead),plants=PlantRows(b),ladders=Ladders(b)});
    }
    void ObserveOriginalPreflight(LawnApp a,Board b){
        if(a.mGameScene==GameScenes.Playing){
            if(!originalPlay)throw new Exception("read-only original preflight must stop before Play");
            ObserveOriginalPlay(a,b);return;
        }
        if(preflightReported||!planned||a.mGameScene!=GameScenes.LevelIntro||a.mSeedChooserScreen==null||
            !b.mCutScene.mPlacedZombies||!b.mCutScene.mSeedChoosing||a.mSeedChooserScreen.mDisabled||
            !a.mSeedChooserScreen.mMouseVisible||a.mSeedChooserScreen.mChooseState!=SeedChooserState.Normal||a.GetDialogCount()!=0)return;
        VerifyFormation(b);
        if(b.mCurrentWave!=0||b.mTotalSpawnedWaves!=0||b.mChallenge.mSurvivalStage!=99||b.mBoardRandSeed!=3||
            b.mSunMoney!=InitialSun||a.mSeedChooserScreen.mSeedsInBank!=0||a.mSeedChooserScreen.mSeedsInFlight!=0)
            throw new Exception("native original preflight state changed");
        if(b.mZombies.Count==0||b.mZombies.Any(z=>z.mDead||!z.mVisible||z.mFromWave!=GameConstants.ZOMBIE_WAVE_CUTSCENE))
            throw new Exception("native street preview contains nonpreview/hidden/dead evidence");
        var rows=Enumerable.Range(0,b.mNumWaves).Select(i=>{
            bool end=false;
            return Enumerable.Range(0,50).Select(j=>{int z=(int)b.mZombiesInWave[i,j];if(z==-1)end=true;return end?-1:z;}).ToArray();
        }).ToArray();
        var digest=Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(
            rows.SelectMany(row=>row).Select(z=>(byte)(z+1)).ToArray())).ToLowerInvariant();
        preflightReported=true;
        Report("PREFLIGHT_READY",new{kind,seed=b.mBoardRandSeed,levelSeed=b.GetLevelRandSeed(),
            stage=b.mChallenge.mSurvivalStage,flags=b.GetSurvivalFlagsCompleted(),wave=b.mCurrentWave,spawned=b.mTotalSpawnedWaves,tick=b.mMainCounter,
            sun=b.mSunMoney,slots=b.mSeedBank.mNumPackets,selected=a.mSeedChooserScreen.mSeedsInBank,
            allowed=new string(Enumerable.Range(0,33).Select(i=>b.mZombieAllowed[i]?'1':'0').ToArray()),roster=Roster(b),
            rows,sha256=digest,preview=b.mZombies.Select(z=>new{type=(int)z.mZombieType,visible=z.mVisible,wave=z.mFromWave}).ToArray(),
            plants=PlantRows(b),ladders=Ladders(b),cobs=NativeCobs(b),mowers=b.mLawnMowers.Count,
            nativePreview=true,noExplicitRngSeed=true,privateScenarioAuthorized=true,readOnlyBeforePlay=!originalPlay});
    }
    void ObserveOriginalPlay(LawnApp a,Board b){
        if(!originalPlay||!preflightReported||a.mGameScene!=GameScenes.Playing||b.mChallenge.mSurvivalStage!=99||b.mBoardRandSeed!=3)
            throw new Exception("unexpected original play fixture lifecycle");
        if(!playEntryReported){
            if(b.mCurrentWave!=0||b.mTotalSpawnedWaves!=0||b.mSunMoney!=InitialSun||!ActualDeck(b).SequenceEqual(Deck("slow",false)))
                throw new Exception("original Play did not enter exact W0 with selected deck");
            VerifyFormation(b);playEntryReported=true;ReportOriginalPlay("ORIGINAL_PLAY_ENTRY",b);
            if(originalAuthor){loadedBoard=b;loaded=true;continuePressed=true;
                foreach(var p in b.mPlants.Where(Live))previousPlants[p]=(p.mRow+1,p.mPlantCol+1,(int)p.mSeedType);
                Report("AUTHOR_VM_ROUND_START",new{stage=b.mChallenge.mSurvivalStage,flags=b.GetSurvivalFlagsCompleted(),tick=b.mMainCounter,sun=b.mSunMoney});}

        }
        // Unit-level lifecycle fixture; run only in the preflight, never author mode.
        // The sole ordinarily placed test puff is sent through Plant.Squish() itself.
        if(originalPlay&&!originalAuthor&&playEntryReported&&b.mMainCounter==2){
            var p=b.mPlants.SingleOrDefault(x=>!x.mDead&&!x.mSquished&&x.mSeedType==SeedType.Puffshroom&&x.mRow==0&&x.mPlantCol==5);
            if(p!=null&&b.mPlants.Count==65){
                p.Squish();
                Report("SLOT_FIXTURE_SQUISH",new {row=p.mRow,col=p.mPlantCol,tick=b.mMainCounter,p.mSquished,p.mDead,p.mPlantHealth,p.mDisappearCountdown,count=b.mPlants.Count});
            }
        }
        if(!playW1Reported&&b.mCurrentWave==1){
            if(b.mTotalSpawnedWaves!=1||b.mSunMoney<InitialSun)throw new Exception("original Play W1 initial state drift");
            VerifyFormation(b);playW1Reported=true;ReportOriginalPlay("ORIGINAL_PLAY_W1",b);
        }
        if(b.mCurrentWave>1)throw new Exception("original play preflight must stop at first wave");
    }
    void ReportOriginalPlay(string tag,Board b){
        var rows=Enumerable.Range(0,b.mNumWaves).Select(i=>{
            bool end=false;return Enumerable.Range(0,50).Select(j=>{int z=(int)b.mZombiesInWave[i,j];if(z==-1)end=true;return end?-1:z;}).ToArray();
        }).ToArray();
        var digest=Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(
            rows.SelectMany(row=>row).Select(z=>(byte)(z+1)).ToArray())).ToLowerInvariant();
        var mowerRows=b.mLawnMowers.Select(m=>new{row=m.mRow+1,type=(int)m.mMowerType,state=(int)m.mMowerState,dead=m.mDead,visible=m.mVisible}).ToArray();
        Report(tag,new{kind,stage=b.mChallenge.mSurvivalStage,seed=b.mBoardRandSeed,levelSeed=b.GetLevelRandSeed(),flags=b.GetSurvivalFlagsCompleted(),
            wave=b.mCurrentWave,spawned=b.mTotalSpawnedWaves,tick=b.mMainCounter,sun=b.mSunMoney,sunInFlight=b.CountSunBeingCollected(),deck=ActualDeck(b),plants=PlantRows(b),ladders=Ladders(b),
            cobs=NativeCobs(b),mowers=mowerRows,sha256=digest,rows,allowed=new string(Enumerable.Range(0,33).Select(i=>b.mZombieAllowed[i]?'1':'0').ToArray()),
            preview=b.mZombies.Count(z=>!z.mDead&&z.mFromWave==GameConstants.ZOMBIE_WAVE_CUTSCENE),combat=b.mZombies.Where(z=>!z.mDead&&z.mFromWave!=GameConstants.ZOMBIE_WAVE_CUTSCENE).Select(z=>new{type=(int)z.mZombieType,row=z.mRow+1,wave=z.mFromWave}).ToArray()});
    }
    void PrepareRoster(Board b){
        if(!make||planned||b.mCurrentWave!=0||b.mChallenge.mSurvivalStage!=0||!b.StageHasFog())throw new Exception("not fresh synthetic chooser");
        var previousRoster=(bool[])b.mZombieAllowed.Clone();int previousSeed=b.mBoardRandSeed;
        try{
            b.mChallenge.mSurvivalStage=99;
            if(fullRound){
                // Declared from the previous independent native roster observations,
                // before any combat outcome. Never search seeds in full-round mode.
                int declared=kind switch {"slow"=>3,"variable"=>5,"fast"=>7,"top"=>24,_=>throw new ArgumentException()};
                b.mBoardRandSeed=declared;Array.Clear(b.mZombieAllowed);b.mChallenge.InitZombieWavesSurvival();
                if(Classify(b.mZombieAllowed)!=kind)throw new Exception("predeclared native roster does not match requested class; do not retry another seed");
                pickedSeed=declared;
            }else{
                for(int i=1;i<=512;i++){
                    b.mBoardRandSeed=i;Array.Clear(b.mZombieAllowed);b.mChallenge.InitZombieWavesSurvival();
                    if(Classify(b.mZombieAllowed)==kind){pickedSeed=i;break;}
                }
            }
            if(pickedSeed<0)throw new Exception("no eligible native roster");
            hasBalloon=b.mZombieAllowed[16];planned=true;
            Report("PLAN",new {kind,seed=pickedSeed,balloon=hasBalloon,roster=Roster(b),deck=Deck(kind,hasBalloon)});
        }finally{
            // Only the short high-round proof sets the stage before native menu picks.
            // The game itself then gives newly selected late-survival cards its
            // documented normal SetPacketType behavior. No packet is edited.
            b.mChallenge.mSurvivalStage=readyProof||lateReady?99:0;b.mBoardRandSeed=previousSeed;Array.Copy(previousRoster,b.mZombieAllowed,previousRoster.Length);
        }
    }
    void Generate(LawnApp a,Board b){
        if(written)return;
        if(!make||!planned||b.mCurrentWave!=0||!b.StageHasFog()||!b.StageIsNight()||!b.StageHasPool()||b.mZombies.Any(z=>!z.mDead)||b.mPlants.Any(Live))throw new Exception("not a fresh isolated fog board");
        if(!ActualDeck(b).SequenceEqual(Deck(kind,hasBalloon)))throw new Exception("native picked deck mismatch");
        // Construct the authorized, preexisting formation only on the new fixture.
        // Fully mature upgrades are normal PlantInitialize types; the four ladder
        // shells use the native post-morph imitator marker (not an active clone).
        for(int r=1;r<=6;r++)for(int c=1;c<=MainTypes[r-1].Length;c++){
            if(r==3||r==4)b.AddPlant(c-1,r-1,SeedType.Lilypad,SeedType.None);
            b.AddPlant(c-1,r-1,(SeedType)MainTypes[r-1][c-1],SeedType.None);
        }
        foreach(var (r,c) in PermanentShells.Concat(TempShells))
            b.AddPlant(c-1,r-1,SeedType.Pumpkinshell,LadderCells.Contains((r,c))?SeedType.Imitater:SeedType.None);
        foreach(var (r,c) in LadderCells)b.AddALadder(c-1,r-1);
        VerifyFormation(b);
        if((readyProof||lateReady)&&b.mSeedBank.mSeedPackets.Take(10).Any(p=>p.mRefreshing||!p.mActive||p.mRefreshCounter!=0||p.mRefreshTime!=0))throw new Exception("native repick seeds not actually ready");
        b.mSunMoney=InitialSun; // seeded finite legal balance only in synthetic checkpoint
        b.mChallenge.mSurvivalStage=99;b.mBoardRandSeed=pickedSeed;b.InitZombieWaves();
        if(Classify(b.mZombieAllowed)!=kind||b.mNumWaves!=20||b.mZombieAllowed[16]!=hasBalloon)throw new Exception("native roster regeneration mismatch");
        if(!fullRound){b.mCurrentWave=19;b.mTotalSpawnedWaves=19;b.mZombieCountDownStart=b.mZombieCountDown=160;}
        if(b.GetSurvivalFlagsCompleted()!=(fullRound?198:199))throw new Exception("wrong global wave convention");
        if(fullRound){
            if(b.mCurrentWave!=0||b.mTotalSpawnedWaves!=0)throw new Exception("full case did not start before W1");
            Report("FULL_START",new{kind,seed=pickedSeed,flags=b.GetSurvivalFlagsCompleted(),wave=b.mCurrentWave,stage=b.mChallenge.mSurvivalStage,tick=b.mMainCounter,spawned=b.mTotalSpawnedWaves,countdown=b.mZombieCountDown,initialCountdown=b.mZombieCountDownStart,sun=b.mSunMoney,cobs=NativeCobs(b),roster=Roster(b),deck=ActualDeck(b),plants=PlantRows(b),ladders=Ladders(b)});
            foreach(var p in b.mPlants.Where(Live))previousPlants[p]=(p.mRow+1,p.mPlantCol+1,(int)p.mSeedType);
            loadedBoard=b;loaded=true;continuePressed=true;make=false;
            return;
        }
        a.WriteCurrentUserConfig();
        var slot=$"docs/userdata/game{a.mPlayerInfo.mId}_{(int)a.mGameMode}.dat";
        b.SaveGame(slot);
        if(!File.Exists(Path.Combine(a.applicationStoragePath,slot)))throw new IOException("no native save");
        File.WriteAllText(Path.Combine(root,"qa-generated-fe-"+kind+(readyProof?"-ready":lateReady?"-late":"")),"New test-only synthetic pre-formed W2000 fog checkpoint; not player progress.");
        Report("CREATED",new {kind,seed=pickedSeed,flags=b.GetSurvivalFlagsCompleted(),tick=b.mMainCounter,cobs=NativeCobs(b),sun=b.mSunMoney,roster=Roster(b),deck=ActualDeck(b),plants=PlantRows(b),ladders=Ladders(b),readyProof,lateReady,slot});
        written=true;Exit();
    }
    void Observe(LawnApp a,Board b){
        if(b==null)return;
        if(!loaded){
            if(a.GetDialog(37) is LawnDialog cont){
                if(b.mCurrentWave!=19||b.mChallenge.mSurvivalStage!=99||Classify(b.mZombieAllowed)!=kind||b.mSunMoney!=InitialSun||!ActualDeck(b).SequenceEqual(Deck(kind,b.mZombieAllowed[16])))throw new Exception("reloaded source disagrees");
                VerifyFormation(b);
                if((readyProof||lateReady)&&b.mSeedBank.mSeedPackets.Take(10).Any(p=>p.mRefreshing||!p.mActive||p.mRefreshCounter!=0||p.mRefreshTime!=0))throw new Exception("ready source lost native repick state");
                Report("RELOADED",new {kind,flags=b.GetSurvivalFlagsCompleted(),tick=b.mMainCounter,sun=b.mSunMoney,slots=b.mSeedBank.mNumPackets,seed=b.mBoardRandSeed,roster=Roster(b),deck=ActualDeck(b),plants=PlantRows(b),ladders=Ladders(b)});
                foreach(var p in b.mPlants.Where(Live))previousPlants[p]=(p.mRow+1,p.mPlantCol+1,(int)p.mSeedType);
                loadedBoard=b;loaded=true;
                if(!lateReady){cont.ButtonDepress(0);continuePressed=true;}
            }return;
        }
        if(lateReady&&!continuePressed){
            // Test-only start barrier in the native Continue dialog. The host
            // first proves stdio connectivity; a failed handshake cannot turn
            // an unassisted fight into a purported script test. No fight ticks
            // or normal gameplay are changed.
            if(File.Exists(Path.Combine(root,"qa-host-ready"))&&a.GetDialog(37) is LawnDialog cont){
                continuePressed=true;cont.ButtonDepress(0);Report("HOST_READY",new{tick=b.mMainCounter});
            }
            return;
        }
        if(lateReady&&terminalReported){
            // Terminal loss was already observed truthfully. Keep this
            // first-party test process alive briefly for the native bridge
            // to report the legitimate lost lifecycle to its own host.
            // No change to any battle update or result.
            if(lostReportedAt>=0){
                if(watch.ElapsedMilliseconds-lostReportedAt>=3000){Report("LOSS_OBSERVER_CLOSED",new{tick=b.mMainCounter,scene=a.mGameScene.ToString()});written=true;Exit();}
                return;
            }
            if(!ReferenceEquals(loadedBoard,b))throw new Exception("native repick replaced board unexpectedly");
            if(b.mChallenge.mSurvivalStage>100)throw new Exception("native stage skipped expected repick");
            if(b.mChallenge.mSurvivalStage==100&&b.mCurrentWave==0&&a.mGameScene==GameScenes.LevelIntro&&a.mSeedChooserScreen!=null){
                Report("NEXT_CHOOSER",new {tick=b.mMainCounter,stage=b.mChallenge.mSurvivalStage,wave=b.mCurrentWave,flags=b.GetSurvivalFlagsCompleted(),scene=a.mGameScene.ToString(),sameBoard=true,plants=PlantRows(b),missingPermanent=Missing(b,true),ladders=Ladders(b)});
                written=true;Exit();
            }
            return;
        }
        if(b.mMainCounter!=lastTick){
            lastTick=b.mMainCounter;
            var alive=b.mZombies.Where(z=>!z.mDead&&!z.IsDeadOrDying()).ToArray();peak=Math.Max(peak,alive.Length);
            foreach(var z in alive)seenZ.Add(z);
            var plants=b.mPlants.Where(Live).ToArray();
            foreach(var pair in previousPlants.ToArray()) if(!plants.Contains(pair.Key)){
                Report("REMOVED",new {tick=b.mMainCounter,row=pair.Value.row,col=pair.Value.col,type=pair.Value.type});previousPlants.Remove(pair.Key);
            }
            foreach(var p in plants)if(!previousPlants.ContainsKey(p)){
                previousPlants[p]=(p.mRow+1,p.mPlantCol+1,(int)p.mSeedType);newPlants.Add(p);
                Report("NATIVE_PLANT",new {tick=b.mMainCounter,row=p.mRow+1,col=p.mPlantCol+1,type=(int)p.mSeedType,imitates=(int)p.mImitaterType,sun=b.mSunMoney});
            }else if(lateReady&&previousPlants[p].type!=(int)p.mSeedType){
                var old=previousPlants[p];previousPlants[p]=(p.mRow+1,p.mPlantCol+1,(int)p.mSeedType);
                Report("MORPH",new {tick=b.mMainCounter,row=p.mRow+1,col=p.mPlantCol+1,previous=old.type,type=(int)p.mSeedType,imitates=(int)p.mImitaterType});
            }
            int frozen=alive.Count(z=>z.mIceTrapCounter>0);
            if(frozen>priorFrozen&&frozen>=3){freezeEvents.Add(b.mMainCounter);Report("FREEZE",new {tick=b.mMainCounter,frozen,alive=alive.Length,combatFrozen=alive.Count(z=>z.mFromWave>=0&&z.mIceTrapCounter>0)});}
            priorFrozen=frozen;
            if(readyProof||lateReady){
                foreach(var g in b.mGridItems.Where(g=>!g.mDead&&g.mGridItemType==GridItemType.Crater))if(craterCells.Add((g.mGridY+1,g.mGridX+1)))Report("CRATER",new {tick=b.mMainCounter,row=g.mGridY+1,col=g.mGridX+1,countdown=g.mGridItemCounter});
            }
            if(b.mCurrentWave!=previous){
                if(b.mCurrentWave==20)wave20Tick=b.mMainCounter;
                Report("WAVE",new {wave=b.mCurrentWave,tick=b.mMainCounter,alive=alive.Length,actual=Types(alive),combatAlive=alive.Count(z=>z.mFromWave>=0),combatActual=Types(alive.Where(z=>z.mFromWave>=0)),sun=b.mSunMoney,missingPermanent=Missing(b,true),ladders=Ladders(b)});previous=b.mCurrentWave;
            }
        }
        if(readyProof&&wave20Tick>=0&&b.mMainCounter-wave20Tick>=1150){
            Report("SHORT_END",new {tick=b.mMainCounter,wave20Tick,freezes=freezeEvents.ToArray(),craters=craterCells.Count,plants=PlantRows(b),slots=ActualDeck(b)});written=true;Exit();return;
        }
        if(a.mGameScene==GameScenes.ZombiesWon||b.mChallenge.mSurvivalStage>99||b.mNextSurvivalStageCounter>0||(b.mCurrentWave==20&&b.mBoardFadeOutCounter>=0)){
            var alive=b.mZombies.Where(z=>!z.mDead&&!z.IsDeadOrDying()).ToArray();
            Report("TERMINAL",new {outcome=a.mGameScene==GameScenes.ZombiesWon?"lost":"stage-transition",scene=a.mGameScene.ToString(),stage=b.mChallenge.mSurvivalStage,wave=b.mCurrentWave,flags=b.GetSurvivalFlagsCompleted(),tick=b.mMainCounter,remaining=alive.Length,combatRemaining=alive.Count(z=>z.mFromWave>=0),combatActual=Types(alive.Where(z=>z.mFromWave>=0)),nextStageCounter=b.mNextSurvivalStageCounter,sun=b.mSunMoney,money=a.mPlayerInfo.mCoins,peak,seen=seenZ.Count,actual=Types(seenZ),cobs=NativeCobs(b),missing=Missing(b,false),missingPermanent=Missing(b,true),plants=PlantRows(b),ladders=Ladders(b),freezeEvents=freezeEvents.ToArray(),elapsed=watch.Elapsed.TotalSeconds});
            var br=typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.GameBridge",true);
            var instance=br.GetProperty("Instance",BindingFlags.Static|BindingFlags.NonPublic).GetValue(null);
            if(instance!=null)Report("COLLECT", br.GetMethod("CollectRequest",BindingFlags.Instance|BindingFlags.NonPublic).Invoke(instance,new object[]{"autocollect status"}));
            else Report("COLLECT_UNAVAILABLE",new{reason="parent-disconnected"});
            if(fullRound&&a.mGameScene==GameScenes.ZombiesWon){
                terminalReported=true;lostReportedAt=watch.ElapsedMilliseconds;return;
            }
            if(lateReady&&a.mGameScene!=GameScenes.ZombiesWon&&b.mNextSurvivalStageCounter>0){
                // Continue the actual native countdown, not an artificial advance.
                // The observer stops writing combat data at the first transition.
                terminalReported=true;return;
            }
            written=true;Exit();
        }
    }
    protected override void Update(GameTime t){
        base.Update(t);if(ExactServiceOnly)return;var a=GlobalStaticVars.gLawnApp;if(a==null||written)return;
        if(watch.Elapsed.TotalMinutes>(fullRound||originalAuthor?35:5)){Report("TIMEOUT",new {phase=make?"create":"play"});Exit();return;}
        if(opened&&originalPreflight){
            if(originalAuthor&&playEntryReported){
                // Author strategy may legitimately change plants and sun before W1.
                // Do not impose the registration-only fixture's no-action assertion.
                if(!playW1Reported&&a.mBoard is Board authorBoard&&a.mGameScene==GameScenes.Playing&&authorBoard.mCurrentWave==1){
                    if(authorBoard.mTotalSpawnedWaves!=1)throw new Exception("author W1 native wave mismatch");
                    playW1Reported=true;ReportOriginalPlay("AUTHOR_VM_W1",authorBoard);
                }
                Observe(a,a.mBoard);return;
            }
            // Read-only mode never selects or Play. The separate first-party
            // Play fixture permits only the native, informational gray-card warning;
            // every other modal remains fail-closed for this explicit late-round deck.
            if(originalPlay&&a.GetDialog(16) is LawnDialog info&&info.mDialogLines=="Grayed out plants are not recommended!"){
                Report("ORIGINAL_PLAY_ADVISORY",new{text=info.mDialogLines});info.KeyDown(KeyCode.Return);
            }
            ObserveOriginalPreflight(a,a.mBoard);return;
        }
        if(opened&&make&&a.mSeedChooserScreen!=null){
            if(!planned)PrepareRoster(a.mSeedChooserScreen.mBoard);
            // Only native advisory dialogs for this explicitly selected ten-card
            // formation. No capability bypass or hidden gameplay writes.
            if(a.GetDialog(16) is LawnDialog info&&info.mDialogLines=="Grayed out plants are not recommended!")info.KeyDown(KeyCode.Return);
            if(a.GetDialog(28) is LawnDialog advisory&&advisory.mLawnYesButton!=null&&a.mSeedChooserScreen.mSeedsInBank==10){
                Report("ADVISORY",new {text=advisory.mDialogLines});advisory.KeyDown(KeyCode.Return);
            }
        }
        if(opened){if(make&&a.mGameScene==GameScenes.Playing)Generate(a,a.mBoard);else if(!make)Observe(a,a.mBoard);return;}
        if(watch.ElapsedMilliseconds<next)return;next=watch.ElapsedMilliseconds+400;
        if(a.mGameScene==GameScenes.Loading)Click(a,401,437);
        else if(a.mGameScene==GameScenes.Menu&&a.GetDialogCount()!=0&&a.mPlayerInfo==null){
            if(!make)throw new Exception("isolated user not restored");
            if(!named)foreach(char c in "FogTest")a.mWidgetManager.KeyChar(new SexyChar(c));named=true;Click(a,389,380);
        }else if(a.mGameScene==GameScenes.Menu&&a.GetDialogCount()==0&&a.mPlayerInfo!=null){
            if(originalPlay||fullRound){
                // Isolated disposable test profile only, never the desktop mixer.
                a.SetMusicVolume(.01);a.SetSfxVolume(.01);
                Report("AUTHOR_VOLUME",new{music=a.GetMusicVolume(),effects=a.GetSfxVolume()});
            }
            if(make){a.mPlayerInfo.mFinishedAdventure=1;a.mPlayerInfo.mHasUnlockedSurvivalMode=true;a.mPlayerInfo.mPurchases[1]=1;a.mPlayerInfo.mPurchases[2]=1;a.mPlayerInfo.mPurchases[4]=1;a.mPlayerInfo.mPurchases[8]=1;a.mPlayerInfo.mPurchases[21]=4;a.mPlayerInfo.mPurchases[29]=1;a.WriteCurrentUserConfig();}
            a.KillGameSelector();opened=true;a.PreNewGame(GameMode.SurvivalEndlessStage4,!make);
            if(originalPreflight)PrepareOriginalPreflight(a,a.mBoard);
        }
    }
}
