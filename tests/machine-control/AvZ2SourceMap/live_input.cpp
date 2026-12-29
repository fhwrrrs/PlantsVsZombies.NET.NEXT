// Independently authored teaching fixture for the old-expression source mapper.
// This file is intentionally NOT directly compiled before migration.
#include <avz.h>
#include <cassert>
#include <iostream>
void AScript(){
    ASetGameSpeed(.1f);
    assert(10.0 / AGetPvzBase()->TickMs()==.1);
    AConnect([]{return true;},[first=-1,request=0LL]()mutable{
        const int now=AGetMainObject()->GameClock();
        const int round=AGetMainObject()->MPtr(0x160)->MRef<int>(0x6C);
        assert(round==0);
        if(first<0){
            first=now;
            assert(10.0/AGetPvzBase()->TickMs()==.1);
            ACard(ASUNFLOWER,1,1);
            request=AvZNext::LastRequestId();
            std::cerr<<"MAPQA observed first native tick "<<now<<" round "<<round<<'\n';
        }
        if(now-first==20){
            assert(10.0/AGetPvzBase()->TickMs()==.1);
            ASetGameSpeed(2.0f);
            assert(10.0/AGetPvzBase()->TickMs()==2.0);
        }
        if(now-first==40){
            const auto* ack=AvZNext::Ack(request);
            assert(ack&&ack->result=="planted");
            assert(AGetPlantPtr(1,1,ASUNFLOWER));
            assert(10.0/AGetPvzBase()->TickMs()==2.0);
            std::cerr<<"MAPQA native tick "<<now<<" confirmed plant at "<<ack->observedTick<<'\n';
            AvZNext::RequestStop();
        }
    });
}
