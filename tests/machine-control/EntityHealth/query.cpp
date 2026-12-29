#include <avz.h>
#include <cstdlib>
void AScript(){
    AConnect([]{return true;},[]{
        auto p=AGetPlantPtr(1,1,APEASHOOTER);
        if(!p||p->Hp()!=200||p->HpMax()!=300)throw std::runtime_error("plant health mismatch");
        const auto* z=&*aAliveZombieFilter.begin();
        if(z->OneHp()!=1000||z->TwoHp()!=200||z->Hp()!=250)throw std::runtime_error("armor health mismatch");
        if(std::getenv("QA_COMBINED")){
            if(z->ExistTime()!=17||z->State()!=70||z->EffectiveAttackLeft()!=471||!AvZNext::PublicGridCooldown(1,1))
                throw std::runtime_error("other extension state lost");
        }
        AvZNext::RequestStop();
    });
}
