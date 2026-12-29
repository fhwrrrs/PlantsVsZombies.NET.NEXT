#include <avz.h>
#include <cassert>
void AScript(){
    ASetReloadMode(AReloadMode::MAIN_UI);
    ASetReloadCancelKey('C');
    ASelectCards({APUFF_SHROOM,ASUN_SHROOM,AICE_SHROOM,ALILY_PAD,ABLOVER,AFUME_SHROOM,APLANTERN,APUMPKIN,AWALL_NUT,AM_ICE_SHROOM},1);
    AConnect('K',[]{ACard(APUFF_SHROOM,1,4);});
    AConnect('P',[]{throw std::logic_error("ordinary P callback must not run on close-key tick");});
    AConnect([]{return AGetMainObject()->GameClock()==39;},[]{ACard(ASUN_SHROOM,1,5);});
    AConnect([]{return AGetMainObject()->GameClock()>=40;},[]{throw std::logic_error("ordinary timed callback must not run after close key");});
}
