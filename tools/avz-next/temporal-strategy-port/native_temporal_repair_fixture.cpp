#include "temporal_port.h"
#include <cmath>
void AScript(){
    TemporalRequireConsent();TemporalDeclareScope();
    ASelectCards({APUFF_SHROOM,ASUNFLOWER,ALILY_PAD,AWALL_NUT,APUMPKIN,AICE_SHROOM,AM_ICE_SHROOM,ABLOVER,APEASHOOTER});
    AConnect([]{return true;},[request=0LL,oldShell=-1,baseId=-1,first=-1]()mutable {
        auto t=AGetMainObject()->GameClock();
        auto shell=AGetPlantPtr(5,1,APUMPKIN);auto base=AGetPlantPtr(5,1,APEASHOOTER);
        if(!shell||!base||base->Hp()<=0||shell->Hp()<=0)throw std::runtime_error("actual repair candidate not alive");
        if(first<0){
            first=t;oldShell=shell->Hp();baseId=base->Id();
            if(oldShell>=2000||AIsSeedUsable(APUMPKIN))throw std::runtime_error("native initial damaged shell/cooldown not observed");
        }
        if(request){
            auto ack=AvZNext::Ack(request);if(!ack)return;
            if(ack->result!="planted"||!ack->plantIdentity||shell->Id()!=*ack->plantIdentity||base->Id()!=baseId||shell->Hp()<=oldShell)
                throw std::runtime_error("real repair ACK / identity / HP mismatch");
            std::cerr<<"TEMPORALREPAIR tick "<<t<<" hp "<<oldShell<<" -> "<<shell->Hp()<<" preservedBase "<<baseId<<'\n';
            AvZNext::RequestStop();return;
        }
        if(!AIsSeedUsable(APUMPKIN))return;
        if(AGetMainObject()->Sun()<125||shell->Hp()>=2000)
            throw std::runtime_error("actual repair HP/sun gate not met");
        int target=AGridToCoordinate(5,1.f).first;
        auto all=TemporalPrivateZombies();
        if(std::any_of(all.begin(),all.end(),[&](auto& z){return std::abs(z.Row()-4)<=1&&std::abs(z.Abscissa()-target)<180;}))
            throw std::runtime_error("actual near threat; repair not submitted");
        oldShell=shell->Hp();
        ACard(APUMPKIN,5,1);request=AvZNext::LastRequestId();
    });
}
