#include <avz.h>
#include <cassert>
#include <iostream>
namespace {
ASeed* seed=nullptr;
std::optional<ASeedArrayOffset> oldOffset;
std::optional<ASeed> captured;
int plantedTick=-1,priorCd=-1;
}
AOnEnterFight(
    auto slot=AGetCardIndex(ASUNFLOWER);
    oldOffset.emplace(AGetMainObject()->SeedArray()+slot);
    seed=AGetMainObject()->SeedArray()+slot;
    assert(seed&&seed->CardType()==ASUNFLOWER);
)
void AScript(){
    aItemCollector.Stop();
    AConnect([]{return true;},[]{
        auto slot=AGetCardIndex(ASUNFLOWER);
        ASeed* again=AGetMainObject()->SeedArray()+slot;
        assert(again==seed);
        auto* live=AGetSeedPtr(ASUNFLOWER);assert(live&&seed->HasCooldownFields());
        assert(seed->Index()==live->Index()&&seed->Cd()==live->Cd()&&seed->IsUsable()==live->IsUsable()&&seed->CanPickUp()==live->CanPickUp());
        const int tick=AGetMainObject()->GameClock();
        if(!captured){
            if(!seed->CanPickUp())return;
            captured.emplace(*seed);
            bool denied=false;try{*seed=*captured;}catch(const std::logic_error&){denied=true;}assert(denied);
            priorCd=captured->Cd();
            ACard(ASUNFLOWER,1,1);
            return;
        }
        bool stale=false;
        try{ASeed* ignored=*oldOffset;(void)ignored;}catch(const std::logic_error&){stale=true;}
        assert(stale);
        auto* plant=AGetPlantPtr(1,1,ASUNFLOWER);
        if(!plant)return;
        if(plantedTick<0)plantedTick=tick;
        assert(captured->Cd()==priorCd); // saved copy remains an owned value
        assert(!seed->CanPickUp()&&seed->RemainingCooldown()>0);
        if(tick>=plantedTick+10){
            assert(seed->Cd()>=9&&seed->Cd()!=captured->Cd());
            std::cerr<<"BORROWQA stable slot="<<slot<<" tick="<<tick<<" elapsed="<<seed->Cd()<<" captured="<<captured->Cd()<<" remaining="<<seed->RemainingCooldown()<<'\n';
            AvZNext::RequestStop();
        }
    });
}
