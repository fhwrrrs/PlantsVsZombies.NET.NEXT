// Own independent regression. Use natural roof preview, not the original tutorial source.
#include <avz.h>
#include <cassert>
#include <iostream>
namespace { ACobManager left,right;long long first=0,second=0; }
void AScript(){
    ASetZombies({APJ_0,ABY_23},ASetZombieMode::INTERNAL);
    ASelectCards({ASUNFLOWER,AKERNEL_PULT,AFLOWER_POT,ACOB_CANNON,ACOFFEE_BEAN,AICE_SHROOM,AM_KERNEL_PULT,APEASHOOTER,AWALL_NUT});
    AConnect(ATime(1,-1099),[]{
        assert(AGetMainObject()->Scene()==4&&ANowTime(1)==-1099&&AGetMainObject()->GameClock()==701);
        left.SetList({{1,1}});right.SetList({{5,6}});
        assert(left.RoofFire(2,8.8625f)==0);first=AvZNext::LastRequestId();
        assert(right.RoofFire(4,7.625f)==0);second=AvZNext::LastRequestId();
    });
    AConnect([]{return first&&second&&AvZNext::Ack(first)&&AvZNext::Ack(second)&&AGetMainObject()->GameClock()>=1090;},[]{
        assert(AvZNext::Ack(first)->observedTick==712&&AvZNext::Ack(first)->result=="fired");
        assert(AvZNext::Ack(second)->observedTick==712&&AvZNext::Ack(second)->result=="fired");
        assert(AvZNext::Pending()==0);std::cerr<<"AVZ2 natural roof: explicit startup, exact callback, 2 real cannon ACKs\n";
        AvZNext::RequestStop();
    });
}
