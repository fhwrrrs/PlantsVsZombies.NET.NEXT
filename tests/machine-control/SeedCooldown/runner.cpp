#include <avz.h>
#include <cassert>
#include <cstdlib>
// Independently written test of the original CardCD arithmetic semantics.
// The actual external original function is only syntax-checked outside the repo.
static int timeLeft(int kind) {
    auto index=AGetSeedIndex(kind);
    if(index<0)return INT_MAX;
    auto card=AGetMainObject()->SeedArray()[index];
    return card.IsUsable()?0:card.InitialCd()-card.Cd()+1;
}
template<class F> void fails(F f) {
    try{f();assert(false);}catch(const std::exception&){}
}
void AScript(){
    AConnect([]{return true;},[]{
        auto bank=AGetMainObject()->SeedArray();
        assert(bank.Count()==4&&AGetMainObject()->SeedArray()->Count()==4);
        auto pea=bank[0],ice=bank[1];
        assert(pea.Type()==APEASHOOTER&&ice.Type()==AIMITATOR&&ice.ImitatorType()==AICE_SHROOM);
        assert(ice.CardType()==AM_ICE_SHROOM&&pea.ImitatorType()==-1);
        assert(AGetSeedIndex(AM_ICE_SHROOM)==1&&AGetSeedIndex(AICE_SHROOM,true)==1);
        assert(AGetSeedIndex(AIMITATOR)==1&&AGetSeedIndex(AICE_SHROOM)==-1);
        assert(AGetSeedIndex(-1)==-1&&AGetSeedPtr(999)==nullptr&&AGetSeedIndex(ACOB_CANNON,true)==-1);
        assert(!AIsSeedUsable(APEASHOOTER)&&!AIsSeedUsable(AGetSeedPtr(APEASHOOTER)));
        assert(!AIsSeedUsable(AM_ICE_SHROOM)&&AIsSeedUsable(ASUNFLOWER));
        assert(AvZNext::RemainingCooldown(AM_ICE_SHROOM)==0);
        assert(timeLeft(ACOB_CANNON)==INT_MAX);
        fails([&]{(void)bank[-1];});fails([&]{(void)bank[4];});
        if(std::getenv("TEST_SEEDCD")){
            assert(pea.HasCooldownFields()&&pea.IsUsable()&&pea.InitialCd()==750&&pea.Cd()==0);
            assert(!ice.IsUsable()&&ice.InitialCd()==5000&&ice.Cd()==5000);
            assert(timeLeft(APEASHOOTER)==0&&timeLeft(AM_ICE_SHROOM)==1);
            assert(!bank[2].HasCooldownFields()&&!bank[3].HasCooldownFields());
            fails([&]{(void)bank[2].IsUsable();});
            fails([&]{(void)bank[3].InitialCd();});
        } else {
            assert(!pea.HasCooldownFields()&&!ice.HasCooldownFields());
            fails([&]{(void)timeLeft(APEASHOOTER);});
            fails([&]{(void)ice.Cd();});
        }
        AvZNext::RequestStop();
    });
}
