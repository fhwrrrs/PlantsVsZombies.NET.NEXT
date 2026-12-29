#include <dsl/shorthand.h>
#include <cassert>
void AScript(){
    aItemCollector.Stop();
    At(1_wave - 100_cs) P(2,7);
    At(1_wave - 50_cs) Do {
        assert(AvZNext::Pending()==0);
        AvZNext::RequestStop();
    };
}
