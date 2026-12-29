#include <avz.h>
#include <cassert>
void AScript(){AConnect([]{return true;},[]{
    auto rows=AvZNext::PrivateCurrentZombieArray();assert(rows.size()==1);
    const auto& z=rows.front();
    auto unavailable=[](auto&& fn){try{fn();}catch(const std::logic_error&){return true;}return false;};
    if(std::getenv("QA_OLD_DETAIL")){
        assert(!z.HasDetails()&&unavailable([&]{(void)z.State();})&&unavailable([&]{(void)z.AttackWidth();}));
    }else if(std::getenv("QA_UNKNOWN_DETAIL")){
        assert(z.HasDetails()&&unavailable([&]{(void)z.State();})&&unavailable([&]{(void)z.Ordinate();})&&unavailable([&]{(void)z.AnimationPtr();})&&unavailable([&]{(void)z.AttackAbscissa();}));
    }else{
        assert(z.HasDetails()&&z.State()==15&&z.StateCountdown()==1700&&z.SlowCountdown()==0&&z.FreezeCountdown()==321&&z.FixationCountdown()==0);
        assert(z.Ordinate()==100&&z.AnimationPtr().CirculationRate()==.25f&&z.AttackAbscissa()==-10&&z.AttackWidth()==40&&z.BulletAbscissa()==10&&z.HurtWidth()==50);
        assert(z.EffectiveAttackLeft()==1140&&z.EffectiveAttackWidth()==40&&z.EffectiveHurtLeft()==1160&&z.EffectiveHurtWidth()==50);
    }
    AvZNext::RequestStop();
});}
