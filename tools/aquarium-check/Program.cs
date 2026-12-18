// Assetless regressions against a published PCGL assembly. No user profile or game is opened.
// These are serializer/menu tests, NOT evidence of winning the level.
using System.Reflection;
using System.Runtime.CompilerServices;
using Lawn;
using Sexy;
static class CheckAquarium
{
    static void Eq<T>(T actual, T expected) where T : IEquatable<T>
    {
        if (!actual.Equals(expected)) throw new InvalidDataException($"Expected {expected}; got {actual}");
    }
    static T Shell<T>() where T : class
    {
        var value = (T)RuntimeHelpers.GetUninitializedObject(typeof(T));
        GC.SuppressFinalize(value);
        return value;
    }
    static void Main()
    {
        var app = Shell<LawnApp>();
        var root = Directory.CreateTempSubdirectory("next-aquarium-check-");
        try {
            typeof(SexyAppBase).GetField("applicationStoragePath")!.SetValue(app, root.FullName);
            app.saveStateLock = new object();
            GlobalStaticVars.gSexyAppBase = app;
            var menu = Shell<MiniGamesWidget>();
            var types = Enumerable.Range(1,20).Select(menu.GetGameModeMiniGames).ToArray();
            Eq(types.Distinct().Count(), 20);
            Eq(menu.GetGameModeMiniGames(0), -1); Eq(menu.GetGameModeMiniGames(21), -1);
            Eq(types[7], 122); Eq(types[6], (int)GameMode.ChallengeSeeingStars);
            Eq(types[8], (int)GameMode.ChallengeBeghouledTwist);
            Eq(types[^1], (int)GameMode.ChallengeFinalBoss);
            Eq(string.Join(",",types.Where(x=>x!=122)),string.Join(",",Enumerable.Range((int)GameMode.MiniGameStart,19)));
            Eq(ChallengeScreen.gChallengeDefs.Count(d=>d.mChallengeMode==GameMode.ChallengeZombiquarium),1);
            Eq(Plant.GetCost(SeedType.ZombiquariumSnorkel,SeedType.None),100);
            Eq(Plant.GetCost(SeedType.ZombiquariumTrophy,SeedType.None),1000);
            var profiles=new ProfileMgr();var p=profiles.AddProfile("AquariumCheck");
            typeof(LawnApp).GetField("_playerInfo",BindingFlags.Instance|BindingFlags.NonPublic)!.SetValue(app,p);
            foreach (var (finished, oldCap, oldOpen, newCap, newOpen) in new[]{
                (0,3,3,3,3), (1,19,7,20,7), (1,19,8,20,9), (1,19,19,20,20), (1,20,8,20,8)}) {
                p.mFinishedAdventure=finished; p.mMiniGamesUnlockable=oldCap; p.mMiniGamesUnlocked=oldOpen;
                profiles.Save(); Eq(p.LoadDetails(),true);
                Eq(p.mMiniGamesUnlockable,newCap); Eq(p.mMiniGamesUnlocked,newOpen);
                profiles.Save(); Eq(p.LoadDetails(),true); Eq(p.mMiniGamesUnlocked,newOpen);
            }
            Eq(app.HasBeatenChallenge(GameMode.ChallengeZombiquarium),false);
            int before=app.GetNumTrophies(ChallengePage.Challenge);
            p.mChallengeRecords[121]=1;
            Eq(app.HasBeatenChallenge(GameMode.ChallengeZombiquarium),true);
            Eq(app.GetNumTrophies(ChallengePage.Challenge),before+1);
            p.mChallengeRecords[121]=2; Eq(app.GetNumTrophies(ChallengePage.Challenge),before+1);
            Console.WriteLine("Aquarium menu, record identity, prices and legacy profile gates: PASS");
        } finally { root.Delete(true); }
    }
}
