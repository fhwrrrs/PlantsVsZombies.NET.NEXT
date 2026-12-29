#include <avz.h>
#include <cassert>
#include <cstdlib>
#include <string_view>
void AScript(){
    const char* expected=std::getenv("PVZ_STARTUP_SUN_EXPECTED");
    if(expected){
        assert(AvZNext::PrivateStartupSun()==std::stoi(expected));
        std::cerr<<"QA_ACTUAL_STARTUP_SUN "<<AvZNext::PrivateStartupSun()<<'\n';
    }else{
        bool rejected=false;
        try{(void)AvZNext::PrivateStartupSun();}catch(const std::logic_error&){rejected=true;}
        assert(rejected);
        std::cerr<<"QA_NO_STARTUP_SUN\n";
    }
    AvZNext::DeclarePrivateScopedMods(2);
    ASelectCards({APEASHOOTER,ASUNFLOWER,APUFF_SHROOM,ALILY_PAD,AWALL_NUT,APUMPKIN,AICE_SHROOM,AM_ICE_SHROOM,ACOFFEE_BEAN},1);
    AConnect([]{return true;},[]{
        bool rejected=false;
        try{(void)AvZNext::PrivateStartupSun();}catch(const std::logic_error&){rejected=true;}
        assert(rejected);std::cerr<<"QA_STARTUP_SUN_ACTIVE_REJECT\n";
        AvZNext::RequestStop();
    });
}
