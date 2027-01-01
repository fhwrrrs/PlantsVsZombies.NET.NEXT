// First-party regression of the 220630 adapter, through the normal v2rt entry.
#include "legacy_runtime.h"
using namespace AvZ;
namespace {
void check(bool pass,const char* what){if(!pass)throw std::runtime_error(what);}
}
void AScript(){
    static_assert(PaoOperator::TIME==1&&PaoOperator::SPACE==0);
    AConnect(ATime(1,0),[]{
        check(GetSeedIndex(14)==1&&GetSeedIndex(14,true)==2&&GetSeedIndex(48)==2,"zero-based, imitator seed lookup");
        check(GetCardIndex(M_ICE_SHROOM)==2&&GetCardIndex(CHERRY_BOMB)==-1&&GetSeedIndex(63)==-1,"card-index vs seed-index");
        check(GetPlantIndex(3,4)==4&&GetPlantIndex(3,4,47)==-2&&GetPlantIndex(3,4,33)==-1,"coffee is a 220630 primary");
        auto coords=std::vector<Grid>{{3,4},{3,4},{6,9}};
        std::vector<int> ids;GetPlantIndices(coords,35,ids);check(ids==std::vector<int>({4,4,-1}),"duplicate indices");
        check(GetPlantIndices(coords,-1)==std::vector<int>({-2,-2,-1}),"batch wildcard differs");
        check(IsZombieExist(1,4)&&!IsZombieExist(1,3),"zombie query");
        auto& p=pao_operator;p.resetPaoList({{1,1},{2,1},{3,1}});p.setNextPao(2);
        p.setSequentialMode(PaoOperator::SPACE);p.pao(4,8.8625f); // must not rewind
        p.setNextPao(3,1);p.skipPao(1);p.pao(6,9); // wraps to first
        PaoOperator::rawPao({{2,1,4,8},{3,1,5,9},{5,1,5,9},{6,3,6,8}});
        check(LegacyCannonRefusals()==3,"pending, cooling, missing sources must not fire");
        CardNotInQueue(1,2,1.6f);Shovel({{5,2.6f},{6,2.6f,true}});
        check(item_collector.getStatus()==RUNNING,"collector default");
        item_collector.setInterval(17);item_collector.pause();
        check(item_collector.getStatus()==PAUSED,"collector pause");
        ice_filler.start({{1,5}});ice_filler.resetFillList({{2,5}});ice_filler.resetIceSeedList({M_ICE_SHROOM,ICE_SHROOM});ice_filler.pause();
        plant_fixer.start(WALL_NUT,{{1,7}});plant_fixer.autoGetFixList();plant_fixer.resetFixList({{3,7}});plant_fixer.resetFixHp(150);plant_fixer.isUseCoffee(false);plant_fixer.pause();
        check(ice_filler.getStatus()==PAUSED&&plant_fixer.getStatus()==PAUSED,"paused maintenance");
    });
    AConnect(ATime(1,1),[]{
        if(auto* receipt=AvZNext::Ack(1))std::fprintf(stderr,"ACK1:%s\n",receipt->result.c_str());
        ice_filler.goOn();plant_fixer.goOn();item_collector.goOn();
        check(ice_filler.getStatus()==RUNNING&&plant_fixer.getStatus()==RUNNING&&item_collector.getStatus()==RUNNING,"resume");
    });
    AConnect(ATime(1,4),[]{
        ice_filler.stop();plant_fixer.stop();item_collector.stop();
        check(ice_filler.getStatus()==STOPPED&&plant_fixer.getStatus()==STOPPED,"stopped maintenance");
    });
    AConnect(ATime(1,5),[]{AvZNext::RequestStop();});
}
