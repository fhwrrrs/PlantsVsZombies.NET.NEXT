#include <dsl/shorthand.h>
#include <cassert>
void AScript(){
 // Default automatic pickup remains active.
 AConnect([]{return AGetMainObject()->GameClock()>=3550;},[started=false]() mutable{
   if(started)return;
   if(!AGetSeedPtr(AICE_SHROOM)->CanPickUp()||!AGetSeedPtr(ADOOM_SHROOM)->CanPickUp()||
      !AGetSeedPtr(ACHERRY_BOMB)->CanPickUp()||!AGetSeedPtr(AJALAPENO)->CanPickUp())return;
   started=true;
   std::cerr<<"ASHQA desired native impact anchors "<<AGetMainObject()->GameClock()+450<<' '<<AGetMainObject()->GameClock()+500<<' '<<AGetMainObject()->GameClock()+650<<' '<<AGetMainObject()->GameClock()+1300<<' '<<AGetMainObject()->GameClock()+2100<<"\n";
   At(now + 450) I(1,1,false);
   At(now + 500) A(6,1);
   At(now + 650) J(6,3);
   At(now + 1300) N({{1,2},{1,1}});
   At(now + 2100) I(2,1,true);
   At(now + 2400) Do {assert(!AGetPlantPtr(2,1,AICE_SHROOM));assert(!AGetPlantPtr(1,1,AICE_SHROOM));assert(!AGetPlantPtr(1,2,ADOOM_SHROOM));AvZNext::RequestStop();};
 });
}
