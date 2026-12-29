#include <avz.h>
#include <cassert>
#include <cstdlib>
void AScript(){
    AvZNext::DeclarePrivateScopedMods(2);
    ASelectCards({ASUNFLOWER,ALILY_PAD,AWALL_NUT,APUMPKIN,AICE_SHROOM,ADOOM_SHROOM,ACOFFEE_BEAN,AGARLIC,APEASHOOTER},1);
    const char* raw=std::getenv("PVZ_ORIGINAL_ASH_TEST");bool late=raw&&std::string_view(raw)=="late";
    AConnect([]{return true;},[start=-1,registered=false,late]()mutable{
        auto& rt=AvZNext::Detail::r();int t=rt.current->tick;
        if(start<0){
            if(!AIsSeedUsable(ADOOM_SHROOM)||!AIsSeedUsable(AICE_SHROOM))return;
            start=t;ACard(ADOOM_SHROOM,1,8);if(!late)ACard(AICE_SHROOM,6,8);return;
        }
        if(!late&&!registered&&t==start+1){
            AvZNext::CorrectOriginalObservedAshEffect(ADOOM_SHROOM,1,8,100);
            if(!late)AvZNext::CorrectOriginalObservedAshEffect(AICE_SHROOM,AGrid{6,8},100);
            registered=true;
        }
        if(t>=start+106&&rt.effectVerifications.empty()){
            assert(registered||late);std::fputs("ORIGINAL_CORRECT_ASH_OK\n",stderr);AvZNext::RequestStop();
        }
    });
}
