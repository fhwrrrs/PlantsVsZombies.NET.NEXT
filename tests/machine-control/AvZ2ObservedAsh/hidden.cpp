#include <avz.h>
#include <cassert>
void AScript(){
    AvZNext::DeclarePrivateScopedMods(2);
    ASelectCards({ASUNFLOWER,ALILY_PAD,AWALL_NUT,APUMPKIN,AICE_SHROOM,ADOOM_SHROOM,ACOFFEE_BEAN,AGARLIC,APEASHOOTER},1);
    AConnect([]{return true;},[start=-1,registered=false]()mutable{
        auto& rt=AvZNext::Detail::r();int t=rt.current->tick;
        if(start<0){
            if(!AIsSeedUsable(ADOOM_SHROOM)||!AIsSeedUsable(AICE_SHROOM))return;
            start=t;ACard(ADOOM_SHROOM,1,8);ACard(AICE_SHROOM,6,8);return;
        }
        if(!registered&&t==start+1){
            AvZNext::VerifyObservedAshEffect(ADOOM_SHROOM,1,8,100);
            AvZNext::VerifyObservedAshEffect(AICE_SHROOM,6,8,100);
            registered=true;
        }
        if(t>=start+106&&rt.effectVerifications.empty()){
            assert(registered);std::fputs("ORIGINAL_FOGLESS_OBSERVED_ASH_OK\n",stderr);AvZNext::RequestStop();
        }
    });
}
