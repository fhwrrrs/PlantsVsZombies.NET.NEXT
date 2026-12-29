#include <avz.h>
#include <cassert>
void AScript(){
    AConnect(ATime(1,0),[]{
        auto v=AvZNext::PublicGridCooldown(1,8);
        assert(v&&v->ice==2990&&v->crater==17000&&v->Remaining()==17000);
        auto clear=AvZNext::PublicGridCooldown(AGrid{2,2});
        assert(clear&&clear->Remaining()==0);
        assert(!AvZNext::PublicGridCooldown(1,9));
        assert(!AvZNext::PublicGridCooldown(0,1));
        AvZNext::RequestStop();
    });
}
