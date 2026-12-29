#include "temporal_port.h"
#include <fstream>
#include <optional>
#include <cmath>
std::optional<TemporalZombieHandle> previous;
int tracked=-1;
float expectedNext=0.f;
void AScript(){
    TemporalRequireConsent();TemporalDeclareScope();
    ASelectCards({ASUNFLOWER,ALILY_PAD,AWALL_NUT,APUMPKIN,AICE_SHROOM,AM_ICE_SHROOM,ACOFFEE_BEAN,AGARLIC,APEASHOOTER});
    AConnect([]{return true;},[]{
        if(!previous){
            auto* file=std::getenv("PVZ_TEMPORAL_QA_FLAT_PATH");
            if(file==nullptr)throw std::logic_error("native QA flat identity file not configured");
            std::ifstream input(file);int flat;std::string extra;
            if(!(input>>flat))return;
            if(input>>extra||flat<0)throw std::logic_error("invalid native QA flat identity");
            TemporalRequireOriginalCoordinates();
            auto values=TemporalPrivateZombies();
            auto raw=AvZNext::PrivateCurrentZombieArray();
            for(const auto& z:values){
                if(z.Type()!=AZOMBONI||z.Abscissa()<700)continue;
                auto match=std::find_if(raw.begin(),raw.end(),[&](const auto& n){return n.Id()==z.Id();});
                if(match==raw.end()||std::abs(match->Abscissa()-z.Abscissa())>.0001f)
                    throw std::runtime_error("actual SDK/private lawn coordinate mismatch");
                auto path=TemporalTryForecast(z.Id(),20);
                if(path.size()!=21||std::abs(path[0]-z.Abscissa())>.0001f||path[1]>=path[0])
                    throw std::runtime_error("native normalized motion projection mismatch");
                auto before=TemporalForecastRefusals;auto denied=TemporalTryForecast(flat,20);
                if(!denied.empty()||TemporalForecastRefusals!=before+1)
                    throw std::runtime_error("native unavailable projection did not conservatively refuse");
                previous.emplace(z);tracked=z.Id();expectedNext=path[1];return;
            }
            throw std::runtime_error("actual native Zamboni source not observed");
        }
        bool stale=false;try{(void)previous->get();}catch(const std::logic_error&){stale=true;}
        if(!stale)throw std::runtime_error("old native temporal view remained readable");
        auto current=TemporalPrivateZombies();
        auto next=std::find_if(current.begin(),current.end(),[](const auto& z){return z.Id()==tracked;});
        if(next==current.end()||std::abs(next->Abscissa()-expectedNext)>.0001f)
            throw std::runtime_error("actual next native frame disagrees with normalized conditional path");
        AvZNext::RequestStop();
    });
}
