#include <avz.h>
#include <cassert>
#include <cstdlib>
#include <optional>
template<class Fn> void reject(Fn&& fn){bool refused=false;try{fn();}catch(const std::exception&){refused=true;}assert(refused);}
void AScript(){
    ASelectCards({APEASHOOTER,ASUNFLOWER,APUFF_SHROOM,ALILY_PAD,AWALL_NUT,APUMPKIN,AICE_SHROOM,AM_ICE_SHROOM,ACOFFEE_BEAN},1);
    AConnect([]{return true;},[n=0,old=std::optional<APlant>{},oldArray=std::optional<APlantArray>{}]()mutable{
        auto* m=AGetMainObject();const bool fog=std::getenv("QA_FULL_PLANT_FOG")!=nullptr,full=std::getenv("QA_FULL_PLANTS")!=nullptr;
        assert(m->Rows()==6&&m->EnemiesHidden()==fog);
        auto arr=m->PlantArray();if(arr.Count()<5)return;
        if(full&&old){reject([&]{(void)old->Id();});reject([&]{(void)old->HpMax();});reject([&]{(void)oldArray->Count();});}
        assert(static_cast<std::size_t>(arr.Count())==aAlivePlantFilter.Size());
        auto* visible=AGetPlantPtr(fog?3:1,fog?1:3,ACOB_CANNON);assert(visible&&visible->State()==35&&visible->StateCountdown()>0&&visible->HpMax()==300);
        if(fog){
            auto* hidden=AGetPlantPtr(3,8,ACOB_CANNON);assert(hidden);
            if(full){
                assert(arr.Count()==9);
                assert(hidden->State()==35&&hidden->StateCountdown()>0&&hidden->HpMax()==300&&hidden->Abscissa()==600);
                auto g=hidden->ObservedHorizontalDefense();assert(g&&g->effectiveDefenseLeft==600&&g->effectiveDefenseWidth==140);
                auto* tall=AGetPlantPtr(5,9,ATALL_NUT);assert(tall&&tall->HpMax()==8000&&tall->Abscissa()==680);
                auto* lifted=AGetPlantPtr(6,1,APEASHOOTER);assert(lifted&&lifted->Id()>=0&&lifted->HpMax()==300);
                assert(AGetPlantIndex(6,1,APEASHOOTER)>=0);
                assert(arr[AGetPlantIndex(6,1,APEASHOOTER)].Id()==lifted->Id());
                assert(AvZNext::ResolvePlantHandle(arr.HandleAt(AGetPlantIndex(6,1,APEASHOOTER))).Id()==lifted->Id());
                assert(AGetCobRecoverTime(hidden)==-1);
                old.emplace(*hidden);oldArray.emplace(arr);
            }else{
                assert(arr.Count()==8);
                reject([&]{(void)hidden->HpMax();});reject([&]{(void)hidden->State();});reject([&]{(void)AGetPlantIndex(6,1,APEASHOOTER);});
            }
            reject([&]{(void)AvZNext::ScheduleRawFire({2,1},3,8,1,9.f);});
            reject([&]{(void)AvZNext::PriorityShovelTarget(6,1.f,{APEASHOOTER});});
            if(std::getenv("QA_FULL_PLANT_HELD")){
                auto b=AvZNext::HeldPriorityShovel(6,1.f,{APEASHOOTER});
                auto h=AvZNext::HeldPriorityShovel(3,8.f,{ACOB_CANNON});
                assert(!b.request&&b.status=="hidden"&&!h.request&&h.status=="hidden");
            }
        }else{
            auto* ice=AGetPlantPtr(2,1,AICE_SHROOM);assert(ice&&ice->IsSleeping()&&ice->HpMax()==300&&ice->Ordinate()==165);
            reject([&]{(void)ice->State();});reject([&]{(void)ice->StateCountdown();});
            if(full){old.emplace(*ice);oldArray.emplace(arr);}
        }
        if(++n==5)AvZNext::RequestStop();
    });
}
