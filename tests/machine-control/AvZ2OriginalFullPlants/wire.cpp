#include <avz.h>
#include <cassert>
#include <cstdlib>
#include <optional>
template<class Fn> void reject(Fn&& fn){bool refused=false;try{fn();}catch(const std::exception&){refused=true;}assert(refused);}
void AScript(){
    AConnect([]{return true;},[old=std::optional<APlant>{},oldArray=std::optional<APlantArray>{}]()mutable{
        const bool full=std::getenv("QA_FULL_PLANTS")!=nullptr;
        const bool partial=std::getenv("QA_PARTIAL_PLANTS")!=nullptr;
        auto* m=AGetMainObject();auto array=m->PlantArray();
        if(!full){
            assert(array.Count()==2&&aAlivePlantFilter.Size()==2);
            assert(AGetPlantIndex(3,8,ACOB_CANNON)==1);
            auto* hidden=AGetPlantPtr(3,8,ACOB_CANNON);assert(hidden&&hidden->Id()==22);
            reject([&]{(void)hidden->HpMax();});reject([&]{(void)hidden->State();});
            reject([&]{(void)AGetPlantIndex(6,1,AICE_SHROOM);});
            AvZNext::RequestStop();return;
        }
        if(old){
            reject([&]{(void)old->HpMax();});reject([&]{(void)old->State();});reject([&]{(void)oldArray->Count();});
        }
        assert(array.Count()==3&&aAlivePlantFilter.Size()==3);
        assert(AGetPlantIndex(6,1,AICE_SHROOM)==0&&AGetPlantIndex(3,8,ACOB_CANNON)==1&&AGetPlantIndex(3,1,ACOB_CANNON)==2);
        auto* lifted=AGetPlantPtr(6,1,AICE_SHROOM);auto* hidden=AGetPlantPtr(3,8,ACOB_CANNON);auto* shown=AGetPlantPtr(3,1,ACOB_CANNON);
        assert(lifted&&hidden&&shown&&lifted->Id()==33&&hidden->Id()==22&&shown->Id()==11);
        ALogger<AConsole> logger;
        logger.Info("PRIVATE_CURRENT #",lifted);
        logger.Info("PUBLIC_CURRENT #",&AvZNext::Detail::r().current->plants[0]);
        APlant detached=*lifted;
        logger.Info("DETACHED #",&detached);
        assert(array[0].Id()==lifted->Id()&&array[1].Id()==hidden->Id()&&array[2].Id()==shown->Id());
        assert(lifted->IsSleeping()&&lifted->Hp()==300&&lifted->HpMax()==300);
        reject([&]{(void)lifted->State();});reject([&]{(void)lifted->StateCountdown();});
        if(partial){reject([&]{(void)hidden->HpMax();});reject([&]{(void)hidden->Abscissa();});assert(!hidden->ObservedHorizontalDefense());reject([&]{(void)hidden->State();});reject([&]{(void)hidden->StateCountdown();});}
        else{
            assert(hidden->Hp()==150&&hidden->HpMax()==300&&hidden->Abscissa()==563&&hidden->Ordinate()==210&&hidden->State()==35&&hidden->StateCountdown()==99);
            auto d=hidden->ObservedHorizontalDefense();assert(d&&d->effectiveDefenseLeft==563&&d->effectiveDefenseWidth==140);
        }
        assert(shown->State()==37&&shown->HpMax()==300);
        assert(AGetPlantIndex(6,1,APEASHOOTER)==-2);
        auto ids=AGetPlantIndices({{6,1},{3,8},{3,1},{3,8}},ACOB_CANNON);
        assert(ids.size()==4&&ids[0]==-2&&ids[1]==1&&ids[2]==2&&ids[3]==1);
        auto ptrs=AGetPlantPtrs({{3,1},{6,1},{3,8}},ACOB_CANNON);
        assert(ptrs[0]==shown&&ptrs[1]==nullptr&&ptrs[2]==hidden);
        // Read-only private index still maps to the actual public identity for
        // existing ordinary cannon recovery and action helpers.
        assert(AGetCobRecoverTime(shown)==0&&AGetCobRecoverTime(2)==0);
        assert(AGetCobRecoverTime(hidden)==-1&&AGetCobRecoverTime(1)==-1&&AGetCobRecoverTime(lifted)==INT_MIN);
        reject([&]{(void)AvZNext::ScheduleRawFire({2,1},3,8,1,9.f);});
        reject([&]{(void)AvZNext::PriorityShovelTarget(6,1.f,{AICE_SHROOM});});
        if(old)AvZNext::RequestStop();else {old.emplace(*hidden);oldArray.emplace(array);}
    });
}
