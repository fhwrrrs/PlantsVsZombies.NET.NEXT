#include <avz.h>
#include <cassert>
#include <iostream>
void AScript(){
 AConnect([]{return true;},[]{
   const auto& f=*AvZNext::Detail::r().current;
   assert(f.main.EnemiesHidden()&&f.plantEffectsAvailable&&f.plantEffects.empty());
   if(f.tick>=150){std::cerr<<"EFFECTQA no hidden effect rows in any observed frame\n";AvZNext::RequestStop();}
 });
}
