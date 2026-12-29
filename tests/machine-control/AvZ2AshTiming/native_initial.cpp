#include <dsl/shorthand.h>
#include <cassert>
void AScript(){
 aItemCollector.Stop();
 AConnect([]{return AGetMainObject()->GameClock()>=3550;},[started=false]() mutable{
   if(started)return;
   if(!AGetSeedPtr(AICE_SHROOM)->CanPickUp()||!AGetSeedPtr(ADOOM_SHROOM)->CanPickUp()||
      !AGetSeedPtr(ACHERRY_BOMB)->CanPickUp()||!AGetSeedPtr(AJALAPENO)->CanPickUp())return;
   started=true;
   std::cerr<<"ASHQA desired native impact anchors "<<AGetMainObject()->GameClock()+450<<' '<<AGetMainObject()->GameClock()+500<<' '<<AGetMainObject()->GameClock()+650<<' '<<AGetMainObject()->GameClock()+1300<<"\n";
   At(now + 450) I(1,1,false);
   At(now + 500) A(1,3);
   At(now + 650) J(1,4);
   At(now + 1300) N({{1,2},{1,1}});
   At(now + 1500) Do {assert(!AGetPlantPtr(1,1,AICE_SHROOM));assert(!AGetPlantPtr(1,2,ADOOM_SHROOM));AvZNext::RequestStop();};
 });
}
