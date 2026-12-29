#include <avz.h>
#include <cassert>
void AScript(){
    AMaidCheats::Stop(); // startup request exercised, actual mode remains stock.
    AConnect([]{return true;},[start=-1,identity=-1]()mutable{
        int tick=AGetMainObject()->GameClock();
        const AZombie* dancer=nullptr;
        for(auto&& z:aAliveZombieFilter)if(z.Type()==ADANCING_ZOMBIE){
            if(identity<0||z.Id()==identity){dancer=&z;break;}
        }
        if(start<0){
            if(dancer&&dancer->State()>=44&&dancer->State()<=49&&dancer->Abscissa()>350&&dancer->Abscissa()<750){
                start=tick;identity=dancer->Id();AMaidCheats::Dancing();
            }
            if(tick>950)throw std::runtime_error("native dancer did not reach regular cycle");
            return;
        }
        if(tick-start==30)AMaidCheats::CallPartner();
        if(tick-start==55)AMaidCheats::Move();
        if(tick-start==85)AMaidCheats::Stop();
        if(tick-start==120)AvZNext::RequestStop();
    });
}
