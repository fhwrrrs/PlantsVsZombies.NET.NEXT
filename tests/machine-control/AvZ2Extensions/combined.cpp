#include <avz.h>
#include <cassert>
#include <cstdlib>
void AScript(){
    if(std::getenv("PVZ_AVZ2_ROSTER"))assert(AGetZombieTypeList()[ABUCKETHEAD_ZOMBIE]);
    AConnect(ATime(1,0),[]{
        auto seed=AGetMainObject()->SeedArray()[0];
        assert(seed.Type()==APEASHOOTER&&!seed.IsUsable()&&seed.InitialCd()==750&&seed.Cd()==350);
        int zcount=0;for(auto& z:aAliveZombieFilter){++zcount;assert(z.Id()==11&&z.ExistTime()==50&&z.SlowCountdown()==100&&z.FreezeCountdown()==30&&z.FixationCountdown()==5);}
        int icount=0;for(auto& i:aAlivePlaceItemFilter){++icount;assert(i.Type()==APlaceItemType::CRATER&&i.Value()==17999);}
        assert(zcount==1&&icount==1);
        AvZNext::RequestStop();
    });
}
