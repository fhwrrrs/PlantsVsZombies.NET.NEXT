#include <avz.h>
#include <cassert>
void AScript(){
 AConnect([]{return true;},[]{
   assert(AGetSeedSunVal(APEASHOOTER)==100);
   assert(!AvZNext::Detail::r().current->cobReadyAvailable&&!AvZNext::Detail::r().current->cobCooldownAvailable);
   AvZNext::RequestStop();
 });
}
