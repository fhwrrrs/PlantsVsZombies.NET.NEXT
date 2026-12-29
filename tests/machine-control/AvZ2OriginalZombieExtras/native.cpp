#include <avz.h>
#include <cassert>
#include <cstdlib>
#include <optional>
#include <iostream>
template<class Fn> void reject(Fn&& fn){bool refused=false;try{fn();}catch(const std::logic_error&){refused=true;}assert(refused);}
void AScript(){
    ASelectCards({APEASHOOTER,ASUNFLOWER,APUFF_SHROOM,ALILY_PAD,AWALL_NUT,APUMPKIN,AICE_SHROOM,AM_ICE_SHROOM,ACOFFEE_BEAN},1);
    AConnect([]{return true;},[count=0,old=std::optional<AZombie>{},oldPrivate=std::optional<AvZNext::PrivateZombieObservation>{},seenEat=false,seenUneaten=false,seenNegative=false]()mutable{
        const bool extras=std::getenv("QA_ORIGINAL_EXTRAS")!=nullptr;
        auto current=AvZNext::PrivateCurrentZombieArray();if(current.size()<6)return;
        auto* m=AGetMainObject();assert(m->Rows()==6&&m->Scene()==2&&!m->EnemiesHidden());
        assert(m->ZombieArray().Count()==int(current.size()));
        if(std::getenv("QA_COMBINED_ORIGINAL")){
            const auto coord=AGridToCoordinate(5,9.f);assert(coord.first==720&&coord.second==460);
            const auto* plant=AGetPlantPtr(5,9,AWALL_NUT);assert(plant&&plant->Row()==4&&plant->Col()==8&&plant->Type()==AWALL_NUT);
            assert(AGetPlantIndex(5,9,APEASHOOTER)==-2);
        }

        if(old&&extras){reject([&]{(void)old->HurtHeight();});reject([&]{(void)old->IsEat();});reject([&]{(void)oldPrivate->BulletOrdinate();});}
        int matches=0;for(const auto& z:aAliveZombieFilter){
            auto it=std::find_if(current.begin(),current.end(),[&](const auto& row){return row.Id()==z.Id();});assert(it!=current.end());
            assert(z.HurtWidth()==it->HurtWidth()&&z.BulletAbscissa()==it->BulletAbscissa());
            if(extras){
                assert(z.HurtHeight()==it->HurtHeight()&&z.BulletOrdinate()==it->BulletOrdinate()&&z.AttackOrdinate()==it->AttackOrdinate()&&z.IsEat()==it->IsEat());
                seenEat=seenEat||z.IsEat();seenUneaten=seenUneaten||!z.IsEat();seenNegative=seenNegative||z.BulletOrdinate()<0||z.AttackOrdinate()<0;
                assert(z.HurtHeight()>=0);
                std::cerr<<"EXTRASQA "<<m->GameClock()<<' '<<z.Id()<<' '<<z.HurtHeight()<<' '<<z.BulletOrdinate()<<' '<<z.AttackOrdinate()<<' '<<int(z.IsEat())<<'\n';
            }else{
                reject([&]{(void)z.HurtHeight();});reject([&]{(void)z.BulletOrdinate();});reject([&]{(void)z.AttackOrdinate();});reject([&]{(void)z.IsEat();});
                reject([&]{(void)it->HurtHeight();});reject([&]{(void)it->IsEat();});
            }
            old.emplace(z);oldPrivate.emplace(*it);++matches;
        }
        assert(matches>=6);++count;
        if(count==5){if(extras)assert(seenEat&&seenUneaten&&seenNegative);std::cerr<<"EXTRASQA completed "<<matches<<" extras="<<extras<<'\n';AvZNext::RequestStop();}
    });
}
