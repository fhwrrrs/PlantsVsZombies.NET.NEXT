#include "temporal_port.h"
#include <optional>
std::optional<TemporalZombieHandle> saved;
void AScript(){
    bool rejected=false;try{TemporalRequireConsent();}catch(const std::logic_error&){rejected=true;}
    if(!rejected)throw std::runtime_error("missing startup consent accepted");
    AConnect(ATime(1,0),[]{
        auto all=TemporalPrivateZombies();
        if(!AvZNext::OriginalLawnCoordinatesActive()||all.size()!=2||all[0].Type()!=AGARGANTUAR||all[0].Abscissa()!=963||all[0].State()!=70||
           all[0].SlowCountdown()!=30||all[0].FreezeCountdown()!=12||all[0].AttackWidth()!=80||all[0].AttackAbscissa()!=20||all[0].EffectiveAttackLeft()!=983||all[0].Ordinate()!=80||
           all[0].AnimationPtr()->CirculationRate()!=.5f||all[1].Type()!=AZOMBONI)
            throw std::runtime_error("full private actual field view mismatch");
        saved=TemporalZombieHandle(all[0]);
        auto unavailable=TemporalTryForecast(all[1].Id(),2);
        if(!unavailable.empty()||TemporalForecastRefusals!=1)throw std::runtime_error("unsupported projection was not empty");
        // A conditional unknown projection must never turn into a planting success.
    });
    AConnect(ATime(1,1),[]{
        bool stale=false;try{(void)saved->get();}catch(const std::logic_error&){stale=true;}
        if(!stale)throw std::runtime_error("stale persistent private view accepted");
        auto all=TemporalPrivateZombies();
        TemporalZombieHandle current(all[0]);
        if(current->StateCountdown()!=7||current->FreezeCountdown()!=11)throw std::runtime_error("fresh view not updated");
        auto path=TemporalTryForecast(all[1].Id(),2);
        if(TemporalForecastRefusals!=1||path.size()!=3||path[0]!=963.f||path[1]!=962.f||path[2]!=961.f)throw std::runtime_error("actual conditional native path wire mismatch");
        AvZNext::RequestStop();
    });
}
