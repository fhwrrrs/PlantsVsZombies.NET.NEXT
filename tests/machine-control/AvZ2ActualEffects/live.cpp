#include <avz.h>
#include <cassert>
#include <iostream>
#ifndef QA_MODE
#define QA_MODE 0
#endif
void AScript(){
    if constexpr(QA_MODE==2){
        AConnect([]{return AGetMainObject()->GameClock()>=3550;},[started=false]()mutable {
            if(started)return;
            if(!AGetSeedPtr(ADOOM_SHROOM)->CanPickUp()||!AGetSeedPtr(ACOFFEE_BEAN)->CanPickUp())return;
            started=true;
            ACard(ADOOM_SHROOM,1,2);
            ACard(ACOFFEE_BEAN,1,2);
            ASetPlantActiveTime(ADOOM_SHROOM,298);
            AConnect(ANowDelayTime(320),[]{
                assert(!AGetPlantPtr(1,2,ADOOM_SHROOM));
                assert(AvZNext::Detail::r().effectVerifications.empty());
                AvZNext::RequestStop();
            });
        });
    }else{
        aIceFiller.Start({{2,1}});
        AConnect(ATime(1,-399),[]{
            aIceFiller.Coffee();
            assert(aIceFiller.Status().phase=="coffee-pending");
            if constexpr(QA_MODE==1)ASetPlantActiveTime(AICE_SHROOM,310);
            else if constexpr(QA_MODE==3)ASetPlantActiveTime(AICE_SHROOM,299);
            else AIce3(298);
        });
        AConnect(ATime(1,-75),[]{
            assert(!AGetPlantPtr(2,1,AICE_SHROOM));
            assert(AvZNext::Detail::r().effectVerifications.empty());
            aIceFiller.Stop();AvZNext::RequestStop();
        });
    }
}
