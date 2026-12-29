#include <avz.h>
#include <stdexcept>
void AScript(){
    AConnect(ATime(1,0),[]{
        auto f=AAliveFilter<AZombie>([](AZombie* z){
            return z->Type()==0&&z->ExistTime()<=ANowTime(1);
        });
        if(f.Empty())throw std::runtime_error("visible refresh helper failed");
        for(auto& z:f){
            if(z.ExistTime()!=0||z.SlowCountdown()!=100||z.FreezeCountdown()!=30||z.FixationCountdown()!=5)
                throw std::runtime_error("wrong timer mapping");
        }
        AvZNext::RequestStop();
    });
}
