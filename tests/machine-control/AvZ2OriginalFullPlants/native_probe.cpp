#include <avz.h>
#include <cassert>
#include <cstdlib>
void AScript(){
    ASelectCards({APEASHOOTER,ASUNFLOWER,APUFF_SHROOM,ALILY_PAD,AWALL_NUT,APUMPKIN,AICE_SHROOM,AM_ICE_SHROOM,ACOFFEE_BEAN},1);
    AConnect([]{return true;},[n=0]()mutable{
        auto* m=AGetMainObject();bool fog=std::getenv("QA_FULL_PLANT_FOG")!=nullptr;
        assert(m->Rows()==6&&m->EnemiesHidden()==fog);
        if(m->PlantArray().Count()<5)return;
        ++n;if(n==5)AvZNext::RequestStop();
    });
}
