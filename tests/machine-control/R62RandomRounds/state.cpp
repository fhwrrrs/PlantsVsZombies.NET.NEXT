#include "legacy_runtime.h"
#include <string>
int roundCounter=0,entered=0,exited=0,before=0,after=0,invoked=0;
ATimeConnectHandle oldRoundHandle;
AOnBeforeScript(++before;)
AOnAfterScript(++after;)
AOnEnterFight(++entered;)
AOnExitFight(++exited;)
static void expect(bool ok){if(!ok)throw std::logic_error("round lifecycle invariant failed");}
void AScript(){
    static int functionCounter=0;
    const int n=++roundCounter;
    expect(++functionCounter==n && before==n && after==n-1 && entered==n-1 && exited==n-1);
    expect(oldRoundHandle.IsStopped() && !AvZ::Port::cursor && AvZ::legacyNamedDeck.empty());
    expect(!AvZNext::Detail::r().current && AvZNext::Detail::r().receipts.empty());
    AvZ::legacyNamedDeck.insert(2);
    AvZ::SetTime(0,1);
    const auto profile=std::getenv("PVZ_R56_FIRST_PARTY_FIXTURE");
    const std::string mode=profile?profile:"";
    ASetReloadMode(mode=="main-only"?AReloadMode::MAIN_UI:AReloadMode::MAIN_UI_OR_FIGHT_UI);
    {
        ASelectCards({ASUNFLOWER},1);
        const auto f=AvZNext::GetRandomRosterChooserContext();
        expect(f.scene==2 && f.round>=0 && f.boardSession==17 && f.ticket>0);
        aRandom.SetSeed(static_cast<unsigned>(901+f.round));
        ASetZombies(ACreateRandomTypeList({0,2},{12,16,17,18,20,22,23,32}));
    }
    if(mode=="cancel")ASetReloadCancelKey('Q');
    // The row is supplied by a file-scope variable, the column by the function static.
    oldRoundHandle=AConnect(ATime(1,0),[n,col=functionCounter,mode]{
        expect(before==n && after==n && entered==n && exited==n-1 && ++invoked==n);
        if(mode=="early"){AvZNext::RequestStop();return;}
        AShovel(roundCounter,col);
    });
    if(n==1)AConnect(ATime(1,1),[n]{if(roundCounter!=n)throw std::logic_error("stale prior-round callback ran");});
}
