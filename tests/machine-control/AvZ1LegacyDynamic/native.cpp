#include "legacy_dynamic.h"
#include <optional>
using namespace AvZ;
PaoOperator unavailable;
LegacyTickRunner firstObservation;
std::optional<LegacyZombie> earlyZombie;
bool earlyProof=false;
void AScript(){
    SelectCards({ASUNFLOWER,APEASHOOTER,APUFF_SHROOM,AWALL_NUT,APUMPKIN,ALILY_PAD,ASQUASH,ACOFFEE_BEAN,AM_ICE_SHROOM});
    LegacyDynamicBegin();
    firstObservation.pushFunc([]{
        if(earlyProof)return;
        auto z=LegacyZombies();
        for(int i=0;i<z.Count();++i){
            auto item=z[i];
            if(item.type()==7&&item.abscissa()>1000&&item.oneHp()==1277){
                earlyZombie=item;earlyProof=true;return;
            }
        }
    });
    SetTime(-50,1);pao_operator.resetPaoList({{1,3},{5,3}});unavailable.resetPaoList({{6,1}});
    ACoLaunch([]()->ACoroutine{
        co_await ATime(1,-50);
        if(ANowTime(1)!=-50||!earlyProof||!earlyZombie)throw std::runtime_error("missing actual early private armour proof or exact lead");
        auto oldSeeds=LegacySeeds();auto oldSeed=oldSeeds[0];
        auto oldZombies=LegacyZombies();auto oldPlants=LegacyPlants();
        std::vector<int> ids;LegacyPlantIndices({{1,3},{5,3},{6,1}},ACOB_CANNON,ids);
        if(ids.size()!=3||ids[0]<0||ids[1]<0||ids[2]>=0||oldPlants[ids[0]].State()!=37||oldPlants[ids[1]].State()!=37)
            throw std::runtime_error("native ready/missing cannon indices or state mismatch");
        bool missing=false;try{(void)oldPlants[ids[2]];}catch(const std::out_of_range&){missing=true;}
        if(!missing)throw std::runtime_error("missing cannon fabricated");
        co_await ATime(1,0);
        if(ANowTime(1)!=0)throw std::runtime_error("native wave anchor mismatch");
        int stale=0;
        try{(void)oldSeed.cd();}catch(const std::logic_error&){++stale;}
        try{(void)earlyZombie->hp();}catch(const std::logic_error&){++stale;}
        try{(void)oldZombies.Count();}catch(const std::logic_error&){++stale;}
        try{(void)oldPlants[0];}catch(const std::logic_error&){++stale;}
        if(stale!=4||!LegacySeeds()[0].isUsable())throw std::runtime_error("native cross-frame view guard failed or seed unavailable");
        Card(SUNFLOWER,1,1);auto sunflower=AvZNext::LastRequestId();
        Card(APEASHOOTER,1,2);auto pea=AvZNext::LastRequestId();
        co_await ATime(1,2);
        auto receipt=[](long long id,std::string_view label){auto a=AvZNext::Ack(id);if(!a||a->result!=label)throw std::runtime_error("native terminal ACK mismatch");};
        receipt(sunflower,"planted");receipt(pea,"planted");
        Shovel(1,1);auto shovel=AvZNext::LastRequestId();
        Card(PUFF_SHROOM,1,1);auto puff=AvZNext::LastRequestId();
        co_await ATime(1,5);
        receipt(shovel,"shoveled");receipt(puff,"planted");
        if(AGetPlantPtr(1,1,ASUNFLOWER)||!AGetPlantPtr(1,1,APUFF_SHROOM)||!AGetPlantPtr(1,2,APEASHOOTER))
            throw std::runtime_error("native same-held-tick shovel/plant result mismatch");
        auto before=AvZNext::LastRequestId();auto refusals=LegacyCannonRefusals();
        unavailable.pao(2,8.75);
        if(AvZNext::LastRequestId()!=before||LegacyCannonRefusals()!=refusals+1)throw std::runtime_error("unavailable cannon request fabricated or silent");
        pao_operator.pao(2,8.75);auto fire=AvZNext::LastRequestId();
        if(fire==before)throw std::runtime_error("actual cannon fire not submitted");
        co_await ATime(1,9);
        receipt(fire,"fired");
        Card(SQUASH,2,8);auto rejected=AvZNext::LastRequestId();
        co_await ATime(1,12);
        receipt(rejected,"seed-not-ready");
        if(AvZNext::Pending()!=0)throw std::runtime_error("native requests not drained");
        AvZNext::RequestStop();
    });
}
