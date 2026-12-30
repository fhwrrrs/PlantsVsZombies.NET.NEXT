// First-party test of equal target-coordinate adapters, not a real game.
#include <avz.h>
#include <cassert>
void AScript(){
    aCobManager.SetList({{1,3},{5,3}});
    AConnect(ATime(1,0),[]{
        ACobManager::RawFire(1,3,2,2.01f);
        AvZNext::ScheduleRawFire(ATime(1,100),5,3,2,2.01f);
    });
    AConnect(ATime(1,101),[]{
        assert(AvZNext::Pending()==0);
        AvZNext::RequestStop();
    });
}
