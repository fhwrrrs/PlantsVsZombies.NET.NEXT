#include <avz.h>
#include <cassert>
int main(){
    auto& r=AvZNext::Detail::r();r.current.emplace();r.current->epoch=3;r.current->tick=7;r.runningCallback=true;
    r.current->main=AMainObject(50,7,2,6,false);
    AZombie giga(1,AGIGA_GARGANTUAR,0,400,6000);
    r.current->zombies.emplace_back(giga,100,70,-1,.35f,3,7);
    r.current->zombies.emplace_back(AZombie(2,AGARGANTUAR,1,400,3000),100,0,-1,-1,3,7);
    r.current->zombies.emplace_back(AZombie(3,AZOMBIE,1,400,200),100,70,-1,.35f,3,7);
    assert(AvZNext::CurrentVisibleGiantHammerRate(1)==.35f);
    assert(!AvZNext::CurrentVisibleGiantHammerRate(2)&&!AvZNext::CurrentVisibleGiantHammerRate(3)&&!AvZNext::CurrentVisibleGiantHammerRate(99));
    r.current->tick=8;assert(!AvZNext::CurrentVisibleGiantHammerRate(1));
    r.current->main=AMainObject(50,8,3,6,true);assert(!AvZNext::CurrentVisibleGiantHammerRate(1));
}
