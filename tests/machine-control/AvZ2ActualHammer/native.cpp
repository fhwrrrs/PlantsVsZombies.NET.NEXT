#include <avz.h>
#include <cassert>
#include <iostream>
namespace {int count=0;std::optional<AAnimation> stale;}
void AScript(){
    aItemCollector.Stop();
    AConnect([]{return true;},[]{
        assert(!AGetMainObject()->EnemiesHidden());
        assert(!AvZNext::CurrentVisibleGiantHammerRate(-1));
        if(stale){
            bool denied=false;
            try{(void)stale->CirculationRate();}catch(const std::runtime_error&){denied=true;}
            assert(denied);stale.reset();
        }
        for(auto& z:aAliveZombieFilter){
            if(z.Type()!=AGIGA_GARGANTUAR||!z.IsHammering())continue;
            auto checked=AvZNext::CurrentVisibleGiantHammerRate(z.Id());
            if(!checked)continue;
            try{
                auto animation=z.AnimationPtr();float rate=animation.CirculationRate();
                assert(std::isfinite(rate)&&rate>=0&&rate<=1&&*checked==rate);
                stale=animation;++count;
                std::cerr<<"HAMMERQA "<<AGetMainObject()->GameClock()<<" "<<z.Id()<<" "<<z.Row()+1<<" "<<rate<<"\n";
            }catch(const std::runtime_error&){
                // Native missing/hidden attack animation explicitly unavailable.
            }
        }
        if(count>=64){std::cerr<<"HAMMERQA actual samples "<<count<<"\n";AvZNext::RequestStop();}
    });
}
