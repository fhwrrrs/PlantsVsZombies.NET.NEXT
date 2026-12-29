#include "legacy_dynamic.h"
using namespace AvZ;
LegacyTickRunner checker;
void AScript(){
    LegacyDynamicBegin();
    checker.pushFunc([]{
        if(AGetMainObject()->GameClock()!=101)return;
        auto live=LegacyZombies();
        if(live.Count()!=2||!LegacyZombieExists(32))throw std::runtime_error("native all-living view incomplete");
        auto target=live[0];
        if(target.isExist()&&!target.isDead()&&target.type()==7&&target.hp()+target.oneHp()>500){
            // This same-tick sequence must remain in native submission order.
            Shovel(target.row()+1,6);
            Card(ASQUASH,target.row()+1,6);
        }else throw std::runtime_error("armour-aware target not selected");
    });
    SetTime(-1,1);Card(SUNFLOWER,3,2);
    ACoLaunch([]()->ACoroutine{
        co_await ATime(1,0);
        auto oldSeeds=LegacySeeds();
        auto savedSeed=oldSeeds[0];
        auto oldZombies=LegacyZombies();
        auto savedZombie=oldZombies[0];
        auto oldPlants=LegacyPlants();
        if(!savedSeed.isUsable()||savedSeed.cd()!=100||savedZombie.oneHp()!=300||
           !LegacyZombieExists(32))throw std::runtime_error("initial current views differ");
        std::vector<int> indices;LegacyPlantIndices({{3,1},{4,1}},ACOB_CANNON,indices);
        if(indices.size()!=2||indices[0]<0||indices[1]>=0||oldPlants[indices[0]].State()!=37)
            throw std::runtime_error("actual cannon index/state differs");
        co_await ATime(1,2);
        int rejected=0;
        try{(void)savedSeed.cd();}catch(const std::logic_error&){++rejected;}
        try{(void)savedZombie.hp();}catch(const std::logic_error&){++rejected;}
        try{(void)oldZombies.Count();}catch(const std::logic_error&){++rejected;}
        try{(void)oldPlants[0];}catch(const std::logic_error&){++rejected;}
        if(rejected!=4||LegacySeeds()[0].cd()!=102||LegacyZombies()[0].oneHp()!=50)
            throw std::runtime_error("cross-frame owned view guard or refreshed read failed");
        Card(SUNFLOWER,4,1);
        AvZNext::RequestStop();
    });
}
