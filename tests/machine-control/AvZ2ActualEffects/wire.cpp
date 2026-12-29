#include <avz.h>
#include <cassert>
void AScript(){
 AConnect([]{return true;},[]{
  const auto& f=*AvZNext::Detail::r().current;
  assert(f.plantEffectsAvailable&&f.plantEffects.size()==1);
  const auto& e=f.plantEffects.front();
  assert(e.sequence==1&&e.identity==8&&e.type==14&&e.row==1&&e.col==1&&e.tick==100);
  AvZNext::RequestStop();
 });
}
