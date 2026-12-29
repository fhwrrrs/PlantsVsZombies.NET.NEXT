#include "legacy_runtime.h"
#include <cassert>
using namespace AvZ;
int main(){
    assert(LegacyName("Mhbg")==AM_ICE_SHROOM && LegacyName("ytzd")==ACHERRY_BOMB);
    bool bad=false;try{(void)LegacyName("unknown");}catch(const std::invalid_argument&){bad=true;}
    assert(bad);
    bad=false;try{SetZombies({0,4,20,4});}catch(const std::logic_error&){bad=true;}
    assert(bad); // authorization absent
    AvZNext::Detail::privateScenarioRound=0;
    AvZNext::Detail::exactRosterEnabled=true; // synthetic unit environment only
    SetZombies({0,4,20,4});
    SetWaveZombies(10,{4,4,0});
    assert(AvZNext::Detail::exactBaseIntent==std::vector<int>({0,4,4}));
    assert(AvZNext::Detail::exactWaveIntent.at(10)==std::vector<int>({4,4,0}));
    assert(AvZNext::Detail::exactPreserveFlagBungees==(PVZNEXT_LEGACY_PRESERVE_FLAG_BUNGEES==1));
    assert(AvZNext::Detail::privateScopedModsIntent==0);
}
