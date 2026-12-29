#include <avz.h>
#include <cassert>
void AScript(){
    assert(AvZNext::PrivateStartupRound()==0);
    AvZNext::DeclarePrivateScopedMods(7);
    ASelectCards({APEASHOOTER,ASUNFLOWER,APUFF_SHROOM,ALILY_PAD,AWALL_NUT,APUMPKIN,AICE_SHROOM,AM_ICE_SHROOM,ACOFFEE_BEAN},1);
    AConnect([]{return true;},[seen=0]()mutable{
        for(const auto& z:aAliveZombieFilter)if(z.Type()==AZOMBIE_YETI)++seen;
        if(AGetMainObject()->GameClock()>=200){
            std::cerr<<"SCOPEDQA private C++ fogless samples "<<seen<<'\n';
            assert(seen>0);
            AvZNext::RequestStop();
        }
    });
}
