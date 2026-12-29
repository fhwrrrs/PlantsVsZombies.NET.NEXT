#include <dsl/shorthand.h>
#include <cassert>
void AScript(){
    assert(AvZNext::PrivateStartupRound()==1000);
    AvZNext::DeclarePrivateScopedMods(7);
    AvZNext::RequirePrivateScenarioRoster({AZOMBIE,APOLE_VAULTING_ZOMBIE,ADANCING_ZOMBIE,ADOLPHIN_RIDER_ZOMBIE,ABALLOON_ZOMBIE,APOGO_ZOMBIE,ABUNGEE_ZOMBIE,ALADDER_ZOMBIE,ACATAPULT_ZOMBIE,AGARGANTUAR,AGIGA_GARGANTUAR},ASetZombieMode::INTERNAL);
    assert(AvZNext::PrivateStartupZombieTypeList()[AGIGA_GARGANTUAR]);
    assert(!AvZNext::PrivateStartupZombieTypeList()[ACONEHEAD_ZOMBIE]);
    ASelectCards({APEASHOOTER,ASUNFLOWER,APUFF_SHROOM,ALILY_PAD,AWALL_NUT,APUMPKIN,AICE_SHROOM,AM_ICE_SHROOM,ACOFFEE_BEAN,ACHERRY_BOMB},1);
    OnWave(1) []{
        auto z=AvZNext::PrivateNewWaveZombies();
        auto origin=AvZNext::PrivateZombiesFromWave(0);
        assert(origin.size()==z.size());
        auto plan=AGetMainObject()->ZombieList();
        std::vector<int> actual,expected;
        for(const auto& p:z)actual.push_back(p.Type());
        for(int i=0;i<50;i++)if(plan[i]!=std::numeric_limits<std::uint32_t>::max())expected.push_back(static_cast<int>(plan[i]));
        std::sort(actual.begin(),actual.end());std::sort(expected.begin(),expected.end());
        assert(actual==expected&&actual.size()==50);
        std::cerr<<"CUSTOMQA strict C++ native first wave "<<actual.size()<<'\n';
        AvZNext::RequestStop();
    };
}
