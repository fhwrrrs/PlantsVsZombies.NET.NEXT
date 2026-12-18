// Against a published production assembly. This process writes ONLY a new disposable fixture.
using System.Reflection;
using System.Runtime.CompilerServices;
using Lawn;
using Sexy;
using Buf = Sexy.Buffer;

bool baseline = args.Contains("--baseline");
void Check(bool ok, string explanation) { if (!ok) throw new Exception(explanation); }
T Blank<T>() where T:class {
    var t = (T)RuntimeHelpers.GetUninitializedObject(typeof(T));
    GC.SuppressFinalize(t);
    return t;
}
var area = Directory.CreateTempSubdirectory("pvz-shop-calendar-");
var previous = Environment.CurrentDirectory;
try {
    Environment.CurrentDirectory = area.FullName;
    Constants.Load600x1000(); GameConstants.Init();
    var app=Blank<LawnApp>(); GlobalStaticVars.gSexyAppBase=app;
    typeof(SexyAppBase).GetField("applicationStoragePath")!.SetValue(app,area.FullName);
    app.saveStateLock=new object();
    var player=new PlayerInfo(1) {mName="BehaviorQA", mUseSeq=1, mFinishedAdventure=1};
    typeof(LawnApp).GetField("_playerInfo", BindingFlags.NonPublic|BindingFlags.Instance)!.SetValue(app, player); // no audio device needed
    var board=Blank<Board>(); app.mBoard=board;board.mApp=app;
    player.mMiniGamesUnlockable=(int)GameMode.MiniGameCount;
    player.mMiniGamesUnlocked=3;
    void Win(GameMode mode, int unlocked, int record) {
        app.mGameMode=mode;
        app.UpdatePlayerProfileForFinishingLevel(); // production level-finish path, not a simulated increment
        Check(player.mMiniGamesUnlocked==unlocked,$"{mode} unlocked expected {unlocked}, actual {player.mMiniGamesUnlocked}");
        var reopened=new PlayerInfo(1);
        Check(reopened.LoadDetails() && reopened.mMiniGamesUnlocked==unlocked &&
            reopened.mChallengeRecords[app.GetCurrentChallengeIndex()]==record,"profile disk readback: "+mode);
    }
    Win(GameMode.ChallengeWarAndPeas,4,1);
    Win(GameMode.ChallengeWarAndPeas,baseline?5:4,2);
    Win(GameMode.ChallengeWallnutBowling,baseline?6:5,1);
    if(!baseline) {
        player.mMiniGamesUnlocked=10; // legacy over-unlocked but legal; never claw any back
        Win(GameMode.ChallengeSlotMachine,10,1);
        Win(GameMode.ChallengeArtChallenge1,10,1); // Limbo is not a standard mini-game trophy
        player.mMiniGamesUnlocked=player.mMiniGamesUnlockable;
        Win(GameMode.ChallengeRainingSeeds,player.mMiniGamesUnlockable,1);
    }
    Console.WriteLine($"G02: first/repeat/distinct wins and profile read-back passed (baseline={baseline}).");
    var store=Blank<StoreScreen>();store.mApp=app;
    for(int i=0;i<4;i++) {
        player.mPurchases[21]=i;
        Check(StoreScreen.GetItemCost(StoreItem.STORE_ITEM_PACKET_UPGRADE)==new[]{75,500,2000,baseline?2000:8000}[i],"tier "+i);
        Check(store.IsItemSoldOut(StoreItem.STORE_ITEM_PACKET_UPGRADE)==(baseline&&i==3),"stock "+i);
    }
    if(!baseline) {
        player.mCoins=7999;Check(!store.CanAffordItem(StoreItem.STORE_ITEM_PACKET_UPGRADE),"cannot afford fourth tier");
        player.mCoins=8000;Check(store.CanAffordItem(StoreItem.STORE_ITEM_PACKET_UPGRADE),"threshold");
        player.mPurchases[21]=4;Check(store.IsItemSoldOut(StoreItem.STORE_ITEM_PACKET_UPGRADE),"cap");
        foreach(var c in new[]{(GameMode.PuzzleIZombieEndless,9),(GameMode.ScaryPotter1,1),(GameMode.ChallengeIce,6),(GameMode.ChallengeSlotMachine,3),(GameMode.ChallengeZombiquarium,2),(GameMode.SurvivalEndlessStage1,10)}) {
            app.mGameMode=c.Item1;int slots=board.GetNumSeedsInBank();Check(slots==c.Item2,$"{c.Item1} slots: {slots}");
        }
        foreach(var layout in new Action[]{Constants.Load320x480, Constants.Load480x800, Constants.Load600x1000}) {
            layout();app.mHeight=Constants.BOARD_HEIGHT;board.mSeedBank=new SeedBank(){mNumPackets=10};
            int prev=-1;
            for(int i=0;i<10;i++){int top=board.GetSeedPacketPositionY(i);int h=Constants.SMALL_SEEDPACKET_HEIGHT;
                Check(top>prev && top+h<=app.mHeight,"visible last slot at "+app.mHeight);prev=top;
                var sp=board.mSeedBank.mSeedPackets[i];sp.mPacketType=SeedType.Peashooter;sp.mY=top;
            }
            for(int i=0;i<10;i++) {
                var sp=board.mSeedBank.mSeedPackets[i];
                Check(board.mSeedBank.MouseHitTest(Constants.SMALL_SEEDPACKET_WIDTH/2, sp.CenterY(), out var hit) &&
                    ReferenceEquals(hit.mObject,sp),"tap card face "+i+" at "+app.mHeight);
            }
            Check(!board.mSeedBank.MouseHitTest(Constants.SMALL_SEEDPACKET_WIDTH,10,out _),"outside bank");
        }
    }
    if (!baseline) {
        const int tag = -0x53420A;
        var readExtension=typeof(SeedBank).GetMethod("ReadBoardExtension", BindingFlags.Instance|BindingFlags.NonPublic)!;
        var writeExtension=typeof(SeedBank).GetMethod("WriteBoardExtension", BindingFlags.Instance|BindingFlags.NonPublic)!;
        foreach (int n in new[]{0,1,6,9,10}) {
            var bank=new SeedBank(){mNumPackets=n}; board.mSeedBank=bank;
            for(int i=0;i<n;i++){bank.mSeedPackets[i].mIndex=i;bank.mSeedPackets[i].mPacketType=(SeedType)i;}
            var bytes=new Buf();Check(bank.SaveToFile(bytes),"bank write");
            const int countAt=46; // GameObject: 38 bytes, followed by two int32 counters
            Check(BitConverter.ToInt32(bytes.Data,countAt)==(n==10?tag:n),"no overlap of format tags");
            Check(bytes.mData.Position==50 + 9*(1+80),"original core size (nine concrete packets)");
            bytes.WriteLong(0x3EECA11); // stand-in for ordinary Board fields after the array
            Check((bool)writeExtension.Invoke(bank,new object[]{bytes})!,"extension write");
            bytes.WriteLong(777);
            var restored=new SeedBank();board.mSeedBank=restored;bytes.SeekFront();
            Check(restored.LoadFromFile(bytes) && restored.mNumPackets==n,"core read");
            Check(bytes.ReadLong()==0x3EECA11,"legacy fields remain aligned");
            Check((bool)readExtension.Invoke(restored,new object[]{bytes})! && bytes.ReadLong()==777,"extension/terminator");
            for(int i=0;i<n;i++) Check(restored.mSeedPackets[i].mIndex==i && restored.mSeedPackets[i].mPacketType==(SeedType)i,"restored packet");
            if(n<10) Check(restored.mSeedPackets[9].mIndex==9,"reserved tenth usable after repick/purchase");
            var corrupt=bytes.mData.ToArray();BitConverter.GetBytes(99).CopyTo(corrupt,countAt);
            Check(!new SeedBank().LoadFromFile(new Buf{Data=corrupt}),"unknown count rejected");
        }
    }
    Console.WriteLine("G01: tier, stock, fixed-slot, tap regions and wire checks passed.");
    var zen=Blank<ZenGarden>();
    var nowField=typeof(ZenGarden).GetField("aNow", BindingFlags.NonPublic|BindingFlags.Instance)!;
    var zone=TimeZoneInfo.Local;
    DateTime Utc(string local) => TimeZoneInfo.ConvertTimeToUtc(DateTime.SpecifyKind(DateTime.ParseExact(local,"yyyy-MM-dd HH:mm",System.Globalization.CultureInfo.InvariantCulture),DateTimeKind.Unspecified),zone);
    void Garden(DateTime last,DateTime now,bool refreshed,string label) {
        var before=new PottedPlant {mLastNeedFulfilledTime=last,mLastWateredTime=last};
        var b=new Buf();before.Save(b);b.SeekFront();var after=new PottedPlant();after.Load(b);
        Check(after.mLastNeedFulfilledTime.Ticks==last.Ticks,"saved time changed");
        nowField.SetValue(zen,now);
        Check(zen.PlantShouldRefreshNeed(after)==refreshed && zen.WasPlantNeedFulfilledToday(after)!=refreshed,label+" "+zone.Id);
    }
    var midnight=Utc("2026-12-31 23:30");
    Garden(midnight,midnight.AddMinutes(45),false,"45 minutes over year boundary");
    Garden(midnight,midnight.AddMinutes(60),!baseline,"exact one hour at year boundary");
    Garden(midnight.AddMilliseconds(900),midnight.AddHours(1).AddMilliseconds(100),!baseline,"one hour in integer PC seconds");
    Garden(midnight,midnight.AddMinutes(75),!baseline,"75 minutes over year boundary");
    Garden(midnight,midnight.AddMinutes(-100),false,"clock rollback");
    Garden(Utc("2026-07-01 00:00"),Utc("2026-07-01 23:00"),false,"same local date");
    Garden(midnight,midnight.AddDays(1),true,"24h");
    if(zone.Id=="America/New_York" || zone.Id=="Eastern Standard Time") {
        Garden(Utc("2026-03-08 00:45"),Utc("2026-03-08 03:15"),false,"spring jump on same day");
        Garden(Utc("2026-03-07 23:45"),Utc("2026-03-08 03:15"),!baseline,"spring midnight");
        Garden(new DateTime(2026,11,1,5,30,0,DateTimeKind.Utc),new DateTime(2026,11,1,6,30,0,DateTimeKind.Utc),false,"duplicate autumn local hour");
    }
    Garden(new DateTime(1,1,1,0,0,0,DateTimeKind.Utc),DateTime.UtcNow,true,"untended legacy plant");
    Console.WriteLine($"G05: local midnight, 1-hour threshold, local day, rollback, old DateTime wire, year/DST cases passed; zone={zone.Id} baseline={baseline}");
} finally {
    Environment.CurrentDirectory=previous;area.Delete(true); // freshly generated private fixture only
}
