#include <dsl/shorthand.h>
#include <cassert>
#include <iostream>
#ifndef QA_ROOF
#define QA_ROOF 0
#endif
#ifndef QA_COLLISION
#define QA_COLLISION 0
#endif
void AScript(){
    if constexpr(QA_COLLISION){
        aCobManager.SetList({{1,1}});
        AConnect([]{return true;},[call=-1,id=0LL]() mutable{
            if(call<0){
                auto* p=AGetPlantPtr(1,1,ACOB_CANNON);
                if(!p||AGetCobRecoverTime(p)!=0)return;
                for(const auto& z:aAliveZombieFilter){
                    float x=z.Abscissa();
                    if(x<520||x>680||z.Row()==0)continue;
                    float col=std::clamp((x-145.f)/80.f,.5f,9.5f);
                    call=AGetMainObject()->GameClock();
                    assert(aCobManager.RoofFire(z.Row()+1,col)==0);id=AvZNext::LastRequestId();
                    std::cerr<<"IMPACTQA current visible collision aim "<<call<<' '<<z.Row()+1<<' '<<x<<'\n';return;
                }
            }else if(AGetMainObject()->GameClock()>call+420&&AvZNext::Pending()==0){
                auto* ack=AvZNext::Ack(id);assert(ack&&ack->result=="fired");AvZNext::RequestStop();
            }
        });
    }else if constexpr(QA_ROOF){
        aCobManager.SetList({{1,1}});
        At(1_wave -1099_cs) Do {
            assert(AGetMainObject()->Scene()==4&&AGetCobRecoverTime(AGetPlantPtr(1,1,ACOB_CANNON))==0);
            assert(aCobManager.RoofFire(2,7)==0);
            std::cerr<<"IMPACTQA roof call "<<AGetMainObject()->GameClock()<<'\n';
        };
        At(1_wave -550_cs) Do {assert(AvZNext::Pending()==0);AvZNext::RequestStop();};
    }else{
        At(1_wave -100_cs) P(2,7);
        At(1_wave -50_cs) Do {assert(AvZNext::Pending()==0);AvZNext::RequestStop();};
    }
}
