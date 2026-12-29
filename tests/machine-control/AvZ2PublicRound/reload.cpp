#include <avz.h>
#include <cassert>
#include <iostream>
namespace {bool entered=false;long long id=0;}
AOnEnterFight(entered=true;std::cerr<<"RELOADQA worker enter\n")
void AScript(){
    ASetReloadMode(AReloadMode::MAIN_UI_OR_FIGHT_UI);
    AConnect([]{return true;},[]{
        assert(entered);
        if(!id){const int r=AGetMainObject()->SurvivalRound();assert(AvZNext::ObservedSurvivalRound()==r);std::cerr<<"ROUNDQA actual public round "<<r<<" tick="<<AGetMainObject()->GameClock()<<"\n";id=AvZNext::ScheduleRawFire({1,40},1,1,2,9);return;}
        if(auto* r=AvZNext::Ack(id)){
            assert(r->result=="fired");
            std::cerr<<"RELOADQA worker receipt "<<r->id<<" "<<r->observedTick<<"\n";
            AvZNext::RequestStop();
        }
    });
}
