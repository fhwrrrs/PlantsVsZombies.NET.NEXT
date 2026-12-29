#include <avz.h>
#include <cassert>
#include <cstdlib>
#include <string>
void AScript(){AConnect([]{return true;},[]{
    auto& z=*aAliveZombieFilter.begin();const auto* which=std::getenv("ZGEOM_CASE");assert(which);std::string mode(which);
    if(mode=="present"){
        assert(z.HasHorizontalGeometry()&&z.AttackAbscissa()==-29&&z.AttackWidth()==70&&z.BulletAbscissa()==36&&z.HurtWidth()==42);
        assert(z.EffectiveAttackLeft()==471&&z.EffectiveAttackWidth()==70&&z.EffectiveHurtLeft()==536&&z.EffectiveHurtWidth()==42);
        assert(z.ExistTime()==10); // alongside previous detail block
    }else{
        assert(!z.HasHorizontalGeometry());bool threw=false;try{(void)z.HurtWidth();}catch(const std::runtime_error&){threw=true;}assert(threw);
    }
    AvZNext::RequestStop();
});}
