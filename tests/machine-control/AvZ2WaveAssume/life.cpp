#include <avz.h>
#include <cassert>
#include <iostream>
void AScript(){
    AConnect([]{return true;},[saved=std::optional<AZombie>{},observed=-1,checked=false]()mutable{
        auto* main=AGetMainObject();
        if(!checked){
            const auto selected=main->SeedArray();
            auto owned=selected[0];
            assert(AGetSeedSunVal(owned)==AGetSeedSunVal(AGetSeedPtr(owned.CardType())));
            ASeed* borrowed=selected+0;assert(AGetSeedSunVal(borrowed)==AGetSeedSunVal(owned));
            bool unbound=false;try{(void)AGetSeedSunVal(&owned);}catch(const std::logic_error&){unbound=true;}assert(unbound);
            checked=true;
        }
        auto current=main->ZombieArray();assert(current.Count()==main->ZombieTotal());
        if(!saved&&current.Count()){
            saved.emplace(current[0]);observed=main->GameClock();
            assert(saved->IsExist()&&!saved->IsDead()&&!saved->IsDisappeared());
            std::cerr<<"LIFEQA actual native current "<<observed<<' '<<saved->Id()<<' '<<saved->Hp()<<"\n";
            return;
        }
        if(saved&&main->GameClock()>observed){
            bool stale=false;try{(void)saved->IsExist();}catch(const std::logic_error&){stale=true;}assert(stale);
            assert(saved->Id()>=0&&saved->Hp()>0);
            if(current.Count())assert(current[0].IsExist()&&!current[0].IsDead());
            std::cerr<<"LIFEQA stale status rejected while owned identity remains "<<main->GameClock()<<' '<<saved->Id()<<"\n";
            AvZNext::RequestStop();
        }
    });
}
