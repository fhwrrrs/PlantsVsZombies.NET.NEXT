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
    if(mode=="legacy-cli"){
        ASelectCards({ASUNFLOWER},1);
        AvZ::SetZombies({0,2,3});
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
