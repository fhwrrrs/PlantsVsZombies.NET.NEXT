#include <avz.h>
#include <cassert>
#include <cstdlib>
#include <optional>
template<class Fn> void reject(Fn&& fn){bool refused=false;try{fn();}catch(const std::logic_error&){refused=true;}assert(refused);}
void AScript(){
    AConnect([]{return true;},[old=std::optional<AZombie>{},oldPrivate=std::optional<AvZNext::PrivateZombieObservation>{}]()mutable{
        bool full=std::getenv("QA_FULL_EXTRAS")!=nullptr;
        bool partial=std::getenv("QA_PARTIAL_EXTRAS")!=nullptr;
        if(std::getenv("QA_ORDINARY_DIRECT")){AZombie fake(1,0,0,100,300);reject([&]{(void)fake.HurtHeight();});reject([&]{(void)fake.IsEat();});AvZNext::RequestStop();return;}
        auto rows=AvZNext::PrivateCurrentZombieArray();assert(rows.size()==2);
        auto zombies=AGetMainObject()->ZombieArray();assert(zombies.Count()==2);
        auto z=zombies[0];const auto& p=rows[0];
        if(!full){
            reject([&]{(void)z.HurtHeight();});reject([&]{(void)z.BulletOrdinate();});reject([&]{(void)z.AttackOrdinate();});reject([&]{(void)z.IsEat();});
            reject([&]{(void)p.HurtHeight();});reject([&]{(void)p.IsEat();});
            assert(z.HurtWidth()==90);AvZNext::RequestStop();return;
        }
        if(old){
            reject([&]{(void)old->HurtHeight();});reject([&]{(void)old->IsEat();});reject([&]{(void)oldPrivate->AttackOrdinate();});
        }
        if(partial){reject([&]{(void)z.HurtHeight();});reject([&]{(void)p.HurtHeight();});}
        else assert(z.HurtHeight()==154&&p.HurtHeight()==154);
        assert(z.BulletOrdinate()==-38&&p.BulletOrdinate()==-38&&z.AttackOrdinate()==-38&&p.AttackOrdinate()==-38);
        assert(z.IsEat()&&p.IsEat()&&!zombies[1].IsEat()&&!rows[1].IsEat());
        assert(z.HurtWidth()==90);
        if(old)AvZNext::RequestStop();else {old.emplace(z);oldPrivate.emplace(p);}
    });
}
