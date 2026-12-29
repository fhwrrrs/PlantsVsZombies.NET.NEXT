#include <avz.h>
#include <cassert>
#include <cstdlib>
#include <iostream>
namespace {int exits=0;bool wantPrivate(){return std::getenv("PVZ_TERMINAL_TEST_PRIVATE")!=nullptr;}}
AOnExitFight(
    assert(++exits==1);
    assert(AvZNext::ObservedFightExitReason()=="lost");
    if(wantPrivate()){
        auto p=AvZNext::PrivateFightExitObservation();
        assert(p.reason=="lost"&&p.scene=="ZombiesWon");
        std::cerr<<"QA_TERMINAL "<<p.tick<<' '<<p.round<<' '<<p.wave<<' '<<p.sun<<' '<<p.flagsCompleted<<' '<<p.scene<<'\n';
    }else{
        bool unavailable=false;try{(void)AvZNext::PrivateFightExitObservation();}catch(const std::logic_error&){unavailable=true;}assert(unavailable);
        std::cerr<<"QA_ORDINARY_TERMINAL_UNAVAILABLE\n";
    }
    bool old=false;try{(void)AGetMainObject()->Sun();}catch(const std::logic_error&){old=true;}assert(old);
)
void AScript(){
    bool unavailable=false;try{(void)AvZNext::PrivateFightExitObservation();}catch(const std::logic_error&){unavailable=true;}assert(unavailable);
    if(wantPrivate())AvZNext::DeclarePrivateScopedMods(1);
    ASelectCards({APEASHOOTER,ASUNFLOWER,APUFF_SHROOM,ALILY_PAD,AWALL_NUT,APUMPKIN,AICE_SHROOM,AM_ICE_SHROOM,ACOFFEE_BEAN},1);
    AConnect([]{return true;},[]{bool unavailable=false;try{(void)AvZNext::PrivateFightExitObservation();}catch(const std::logic_error&){unavailable=true;}assert(unavailable);});
}
