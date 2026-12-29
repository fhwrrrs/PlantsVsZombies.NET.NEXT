#include <avz.h>
#include <cassert>
void AScript(){
    AConnect(ATime(1,0),[]{
        auto& z=*aAliveZombieFilter.begin();
        assert(z.Id()==11&&z.ExistTime()==10&&z.SlowCountdown()==3&&z.FreezeCountdown()==2&&z.FixationCountdown()==1);
        assert(z.State()==70&&z.IsHammering()&&z.Ordinate()==420&&z.AnimationPtr()->CirculationRate()==.5f);
        assert(z.AttackAbscissa()==-29&&z.AttackWidth()==70&&z.HurtWidth()==42&&z.EffectiveAttackLeft()==471);
        assert(AAsm::GetPlantRejectType(0,0,0)==AAsm::NIL);
        assert(AAsm::GetPlantRejectType(0,0,1)==AAsm::UNAVAILABLE);
        auto visible=AvZNext::PublicGridCooldown(1,1);
        assert(visible&&visible->Remaining()==220&&visible->ice==220&&visible->crater==100);
        assert(!AvZNext::PublicGridCooldown(1,2));
        AvZNext::RequestStop();
    });
}
