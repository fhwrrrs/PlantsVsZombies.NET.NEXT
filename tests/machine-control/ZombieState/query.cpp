#include <avz.h>
#include <optional>
#include <stdexcept>
std::optional<AAnimation> kept;
int observations=0;
void AScript(){
    AConnect([]{return true;},[]{
        bool foundG=false,foundJ=false;
        for(auto& z:aAliveZombieFilter){
            if(z.Type()==23){
                if(!z.IsHammering()||z.State()!=70||z.Ordinate()!=420)throw std::runtime_error("hammer or ordinate mismatch");
                float expected=observations==0?.25f:.5f;
                if(z.AnimationPtr()->CirculationRate()!=expected)throw std::runtime_error("current animation mismatch");
                if(observations==0)kept=z.AnimationPtr();
                else{
                    bool stale=false;
                    try{(void)kept->CirculationRate();}catch(const std::runtime_error&){stale=true;}
                    if(!stale)throw std::runtime_error("stale animation was accepted");
                }
                bool unavailable=false;
                try{(void)z.StateCountdown();}catch(const std::runtime_error&){unavailable=true;}
                if(!unavailable)throw std::runtime_error("invented hammer countdown");
                foundG=true;
            }
            if(z.Type()==15){
                if(z.IsHammering()||z.State()!=16||z.StateCountdown()!=110-observations)
                    throw std::runtime_error("jack cue mismatch");
                foundJ=true;
            }
        }
        if(!foundG||!foundJ)throw std::runtime_error("expected visible entities");
        if(++observations==2)AvZNext::RequestStop();
    });
}
