#include <dsl/shorthand.h>
#include <cassert>
void AScript(){
 // Default ordinary pickup remains enabled to avoid legitimate sun click occlusion.
 aIceFiller.Start({{2,1}});
 At(1_wave -100_cs) I();
 At(1_wave -80_cs) Do {
   assert(!AGetPlantPtr(2,1,AICE_SHROOM));
   assert(aIceFiller.Status().completed==1);
   aIceFiller.Stop();AvZNext::RequestStop();
 };
}
