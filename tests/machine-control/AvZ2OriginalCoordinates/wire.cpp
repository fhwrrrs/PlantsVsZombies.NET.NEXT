#include <avz.h>
#include <cassert>
void AScript(){AConnect([]{return true;},[]{
    const bool active=AvZNext::OriginalLawnCoordinatesActive();
    const bool expected=std::getenv("QA_ORIGINAL_COORDS")!=nullptr;
    assert(active==expected);
    const int offset=active?AvZNext::OriginalLawnOffset():0;
    assert(offset==(active?137:0));
    auto p=AGridToCoordinate(1,1.f);assert(p.first==217-offset&&p.second==120);
    auto z=AGetMainObject()->ZombieArray();assert(z.Count()==1);
    assert(z[0].Abscissa()==656-offset&&z[0].NativeBoardAbscissa()==656&&z[0].AttackAbscissa()==20&&z[0].AttackWidth()==50);
    assert(z[0].EffectiveAttackLeft()==676-offset&&z[0].EffectiveHurtLeft()==692-offset);
    auto plants=AGetMainObject()->PlantArray();assert(plants.Count()==1);
    assert(plants[0].Abscissa()==177-offset&&plants[0].NativeBoardAbscissa()==177&&plants[0].Ordinate()==80);
    assert(plants[0].ObservedHorizontalDefense()->effectiveDefenseLeft==207-offset&&plants[0].ObservedHorizontalDefense()->effectiveDefenseWidth==20);
    AvZNext::RequestStop();
});}
