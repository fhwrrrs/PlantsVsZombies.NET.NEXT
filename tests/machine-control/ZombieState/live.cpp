// Independent, ordinary, read-only observer. The synthetic fixture has real
// mature cobs and a naturally generated high-wave roster; no combat writes.
#include <avz.h>
#include <iostream>
#include <map>
#include <stdexcept>
struct Seen {int tick;float value;};
std::map<int,Seen> giants,jacks;
bool hammer=false,pop=false;
void step(){
    int now=AGetMainObject()->GameClock();
    for(auto& z:aAliveZombieFilter){
        if(!hammer&&(z.Type()==23||z.Type()==32)&&z.IsHammering()){
            if(z.State()!=70)throw std::runtime_error("inconsistent hammer predicate");
            float rate=z.AnimationPtr()->CirculationRate();float y=z.Ordinate();
            auto [i,first]=giants.emplace(z.Id(),Seen{now,rate});
            if(!first&&now-i->second.tick>=5&&rate>i->second.value){
                hammer=true;std::cerr<<"ZSTATE LIVE hammer "<<z.Id()<<" "<<i->second.tick<<" "<<i->second.value<<" "<<now<<" "<<rate<<" y "<<y<<'\n';
            }
        }
        if(!pop&&z.Type()==15&&z.State()==16){
            int cd=z.StateCountdown();float y=z.Ordinate();
            auto [i,first]=jacks.emplace(z.Id(),Seen{now,static_cast<float>(cd)});
            if(!first&&now-i->second.tick>=5&&i->second.value>cd){
                // Only ordinary uninterrupted counters; freezes are not assumed.
                if(z.FreezeCountdown()==0&&z.FixationCountdown()==0&&i->second.value-cd!=now-i->second.tick)
                    throw std::runtime_error("unexpected visible jack countdown progression");
                pop=true;std::cerr<<"ZSTATE LIVE jack "<<z.Id()<<" "<<i->second.tick<<" "<<i->second.value<<" "<<now<<" "<<cd<<" y "<<y<<'\n';
            }
        }
    }
    if(hammer&&pop)AvZNext::RequestStop();
}
void AScript(){
    aItemCollector.Stop(); // explicit ordinary host policy, no auto pickup
    AConnect([]{return true;},[]{step();});
}
