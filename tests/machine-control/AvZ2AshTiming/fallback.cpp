#include <dsl/shorthand.h>
#include <cassert>
void AScript(){
    // I defaults to trying the imitator. The selected deck deliberately
    // has no imitator, so only the normal card can be scheduled.
    At(1_wave + 2200_cs) I(1,1);
    // First candidate is actual water without lily; native rejection
    // projection must choose the second visible legal land cell.
    At(1_wave + 3050_cs) N({{3,1},{1,2}});
    At(1_wave + 3300_cs) Do {
        assert(!AGetPlantPtr(1,1,AICE_SHROOM));
        assert(!AGetPlantPtr(1,2,ADOOM_SHROOM));
        AvZNext::RequestStop();
    };
}
