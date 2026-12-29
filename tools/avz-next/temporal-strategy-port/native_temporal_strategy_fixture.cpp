#include "temporal_port.h"
#include <fstream>
#include <cmath>
#include <cassert>
bool safeFodder(const TemporalNativeZombie& threat,int col){
    const auto path=TemporalTryForecast(threat.Id(),20);
    if(path.empty())return false;
    const int target=AGridToCoordinate(threat.Row()+1,static_cast<float>(col)).first;
    const float x=path.back();
    return std::max(x+10.f,target+30.f)>std::min(x+143.f,target+50.f);
}
void AScript(){
    TemporalRequireConsent();TemporalDeclareScope();
    ASelectCards({APUFF_SHROOM,ASUNFLOWER,ALILY_PAD,AWALL_NUT,APUMPKIN,AICE_SHROOM,AM_ICE_SHROOM,ABLOVER,APEASHOOTER});
    AConnect([]{return true;},[receipt=0LL,repair=0LL,oldShell=-1,jackTick=-1]()mutable{
        auto t=AGetMainObject()->GameClock();
        if(t<5)return;
        auto all=TemporalPrivateZombies();
        if(!receipt){
            auto car=std::find_if(all.begin(),all.end(),[](const auto& z){return z.Type()==AZOMBONI&&z.Row()==0;});
            auto* flatPath=std::getenv("PVZ_TEMPORAL_QA_FLAT_PATH");
            if(!flatPath)throw std::runtime_error("flat fixture ID not configured");
            std::ifstream f(flatPath);int flatId;if(!(f>>flatId))return;
            if(car==all.end())throw std::runtime_error("real car unavailable");
            auto before=AvZNext::LastRequestId();
            if(!TemporalTryForecast(flatId,20).empty()||AvZNext::LastRequestId()!=before||TemporalForecastRefusals!=1)
                throw std::runtime_error("unsupported prediction must refuse without action");
            auto nearCar=std::find_if(all.begin(),all.end(),[](const auto& z){return z.Type()==AZOMBONI&&z.Row()==1;});
            if(nearCar==all.end()||safeFodder(*nearCar,8)||AvZNext::LastRequestId()!=before)
                throw std::runtime_error("near crush risk must refuse without action");
            if(!safeFodder(*car,1)||!AIsSeedUsable(APUFF_SHROOM))
                throw std::runtime_error("actual safe cell / available free puff not observed");
            auto jack=std::find_if(all.begin(),all.end(),[](const auto& z){return z.Type()==AJACK_IN_THE_BOX_ZOMBIE;});
            if(jack==all.end()||jack->State()!=16||jack->StateCountdown()>200||jack->Row()!=5||
               std::abs(jack->Abscissa()-AGridToCoordinate(6,9.f).first)>100||AvZNext::LastRequestId()!=before)
                throw std::runtime_error("actual imminent Jack danger gate failed");
            jackTick=jack->StateCountdown();
            auto shell=AGetPlantPtr(5,1,APUMPKIN);auto base=AGetPlantPtr(5,1,APEASHOOTER);
            if(!shell||shell->Hp()>=2000||shell->Hp()<=0||!base||base->Hp()<=0)
                throw std::runtime_error("native HP threshold not observed");
            oldShell=shell->Hp();
            ACard(APUFF_SHROOM,1,1);receipt=AvZNext::LastRequestId();
            if(receipt<=before)throw std::runtime_error("safe actual action not queued");
            return;
        }
        auto ack=AvZNext::Ack(receipt);if(!ack)return;
        auto p=AGetPlantPtr(1,1,APUFF_SHROOM);
        if(ack->result!="planted"||!ack->plantIdentity||!p||p->Id()!=*ack->plantIdentity||p->Hp()<=0)
            throw std::runtime_error("actual safe fodder terminal ACK, identity and native HP do not match");
        if(!repair){
            auto jack=std::find_if(all.begin(),all.end(),[](const auto& z){return z.Type()==AJACK_IN_THE_BOX_ZOMBIE;});
            if(jack==all.end()||jack->StateCountdown()>=jackTick)
                throw std::runtime_error("native Jack countdown did not decrease");
            if(!AIsSeedUsable(APUMPKIN)){
                auto prior=AvZNext::LastRequestId();
                auto seed=AGetSeedPtr(APUMPKIN);
                auto shell=AGetPlantPtr(5,1,APUMPKIN);
                if(!seed||!shell||shell->Hp()>=2000||shell->Hp()<=0||prior!=receipt)
                    throw std::runtime_error("actual cooldown / worn shell gate unavailable");
                std::cerr<<"TEMPORALSTRATEGY safe plant "<<p->Id()<<" hp "<<p->Hp()
                    <<" wornShell "<<shell->Hp()<<" jack "<<jackTick<<"->"<<jack->StateCountdown()
                    <<" rejected repair due native seed unavailable; no operation submitted\n";
                AvZNext::RequestStop();return;
            }
            ACard(APUMPKIN,5,1);repair=AvZNext::LastRequestId();return;
        }
        auto repairAck=AvZNext::Ack(repair);if(!repairAck)return;
        auto shell=AGetPlantPtr(5,1,APUMPKIN);auto base=AGetPlantPtr(5,1,APEASHOOTER);
        if(repairAck->result!="planted"||!repairAck->plantIdentity||!shell||shell->Id()!=*repairAck->plantIdentity||shell->Hp()<=oldShell||!base||base->Hp()<=0)
            throw std::runtime_error("native repair ACK and actual shell health / base mismatch");
        std::cerr<<"TEMPORALSTRATEGY confirmed "<<p->Id()<<" hp "<<p->Hp()<<" refused "<<TemporalForecastRefusals<<" repaired "<<oldShell<<" -> "<<shell->Hp()<<" jack "<<jackTick<<'\n';
        AvZNext::RequestStop();
    });
}
