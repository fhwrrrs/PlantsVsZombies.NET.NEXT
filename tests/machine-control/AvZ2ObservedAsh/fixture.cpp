#include <avz.h>
#include <cassert>
#include <cstdlib>
namespace{
std::string mode(){const auto* m=std::getenv("PVZ_OBS_ASH_QA");return m?m:"normal";}
int start=-1;bool called=false;
}
void AScript(){
    AConnect([]{return true;},[]{
        auto& rt=AvZNext::Detail::r();const int t=rt.current->tick;const auto m=mode();
        if(start<0){
            if(m=="native"&&(!AIsSeedUsable(ADOOM_SHROOM)||!AIsSeedUsable(AICE_SHROOM)))return;
            start=t;
            ACard(ADOOM_SHROOM,1,1);
            if(m=="dup-intent")ACard(ADOOM_SHROOM,1,1);
            if(m=="normal"||m=="native")ACard(AICE_SHROOM,6,1);
            return;
        }
        const int wait=m=="stale"?4:m=="replaced"?2:1;
        if(!called&&t>=start+wait){
            AvZNext::VerifyObservedAshEffect(ADOOM_SHROOM,1,1,100);
            if(m=="normal"||m=="native"){
                AvZNext::VerifyObservedAshEffect(AICE_SHROOM,AGrid{6,1},100);
                bool denied=false;try{AvZNext::VerifyObservedAshEffect(ADOOM_SHROOM,1,1,100);}
                catch(const std::logic_error&){denied=true;}assert(denied);
            }
            called=true;
        }
        if(t>=start+106&&rt.effectVerifications.empty()){
            assert(called);
            std::fputs("OBSERVED_ASH_OK\n",stderr);AvZNext::RequestStop();
        }
    });
}
