#include <avz.h>
#include <cassert>
#include <cstdlib>
void AScript(){
    int phase=std::atoi(std::getenv("QA_RING_PHASE"));assert(phase>=1&&phase<=4);
    if(phase==1)ASelectCards({ASUNFLOWER,APEASHOOTER,ALILY_PAD,AWALL_NUT,APOTATO_MINE,ACHERRY_BOMB,ASQUASH,ATANGLE_KELP,ATALL_NUT,ABLOVER},1);
    AConnect([]{return true;},[phase,request=0LL]()mutable{
        auto plant=AGetPlantPtr(1,2,ASUNFLOWER);
        if(!request){
            if(phase==1){assert(!plant);ACard(ASUNFLOWER,1,2);request=AvZNext::LastRequestId();return;}
            if(phase==4){assert(!plant);std::cerr<<"RINGQA cancel preserves changed board\n";AvZNext::RequestStop();return;}
            assert(plant);
            if(phase==2){AShovel(1,2);request=AvZNext::LastRequestId();return;}
            std::cerr<<"RINGQA native restored sunflower "<<plant->Id()<<" tick="<<AGetMainObject()->GameClock()<<'\n';AvZNext::RequestStop();return;
        }
        const auto* ack=AvZNext::Ack(request);if(!ack)return;
        assert(ack->result==(phase==1?"planted":"shoveled")&&bool(plant)==(phase==1));if(phase==1)ABackToMain();else AvZNext::RequestStop();
    });
}
