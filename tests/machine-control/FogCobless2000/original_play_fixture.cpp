// First-party registration-only witness. This contains no author combat code.
// Public audited branch facts: slow has both Garg variants, no Balloon uses Puff.
#include <avz.h>
#include <cassert>
#include <iostream>
#include <vector>
static bool firstSeen=false;
void AScript(){
    assert(AvZNext::PrivateStartupRound()==99&&AvZNext::PrivateStartupSun()==5000);
    const auto types=AGetZombieTypeList();
    assert(types[AGARGANTUAR]&&types[AGIGA_GARGANTUAR]);
    assert(!types[ABALLOON_ZOMBIE]); // declared seed3 fixture, not result-based selection
    AvZNext::DeclarePrivateScopedMods(2);
    // Audited startup selection for default/DEMO slow branch, not any fighting operation.
    const std::vector<int> deck={AICE_SHROOM,ADOOM_SHROOM,APUMPKIN,AFUME_SHROOM,ACHERRY_BOMB,AJALAPENO,ASQUASH,ALILY_PAD,AM_DOOM_SHROOM,APUFF_SHROOM};
    ASelectCards(deck,1);
    AConnect([]{return !firstSeen;},[]{
        firstSeen=true;
        assert(ANowWave()==0&&AGetMainObject()->Sun()==5000);
        std::cerr<<"PREPLAY-FIRST tick="<<AGetMainObject()->GameClock()<<" wave="<<ANowWave()<<" sun="<<AGetMainObject()->Sun()<<'\n';
    });
    AConnect([]{return ANowWave()>=1;},[]{
        assert(ANowWave()==1&&ANowTime(1)==0&&AGetMainObject()->Sun()>=5000);
        std::cerr<<"PREPLAY-W1 tick="<<AGetMainObject()->GameClock()<<" wave="<<ANowWave()<<" time="<<ANowTime(1)<<" sun="<<AGetMainObject()->Sun()<<'\n';
        AvZNext::RequestStop();
    });
}
