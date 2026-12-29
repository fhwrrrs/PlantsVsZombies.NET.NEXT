#include <avz.h>
#include <cassert>
#include <cstdlib>
#include <type_traits>
static_assert(!std::is_constructible_v<APlantArray,const std::vector<APlant>&,long long,int>);
static_assert(!std::is_constructible_v<AvZNext::PlantObservationHandle,int,long long,int>);
void AScript(){
    AConnect([]{return true;},[old=std::optional<APlantArray>{},copy=std::optional<APlantArray>{},handle=std::optional<AvZNext::PlantObservationHandle>{},oldIndex=-1]()mutable{
        const bool original=std::getenv("QA_ORIGINAL_PLANT_LOOKUP")!=nullptr;
        assert(AvZNext::OriginalPlantLookupActive()==original);
        auto array=AGetMainObject()->PlantArray();
        if(!old){
            assert(array.Count()==2);oldIndex=AGetPlantIndex(1,1,APEASHOOTER);assert(oldIndex==0&&array[0].Id()==10);
            old.emplace(array);copy.emplace(array);
            if(original){handle.emplace(array.HandleAt(oldIndex));assert(handle->Epoch()==9&&handle->Tick()==100&&handle->Id()==10&&AvZNext::ResolvePlantHandle(*handle).Id()==10);}
            else{bool rejected=false;try{(void)array.HandleAt(oldIndex);}catch(const std::logic_error&){rejected=true;}assert(rejected);}
            return;
        }
        // The same raw integer now names a different plant. The API cannot
        // infer its provenance from int, but guarded arrays and handles reject.
        assert(array.Count()==1&&array[oldIndex].Id()==20);
        if(original){
            for(int which=0;which<5;++which){bool stale=false;try{
                if(which==0)(void)old->Count();
                if(which==1)(void)(*old)[oldIndex];
                if(which==2)(void)(*copy)[oldIndex];
                if(which==3)(void)old->HandleAt(oldIndex);
                if(which==4)(void)AvZNext::ResolvePlantHandle(*handle);
            }catch(const std::logic_error&){stale=true;}assert(stale);}
            auto current=array.HandleAt(AGetPlantIndex(2,2,AWALL_NUT));
            assert(current.Id()==20&&current.Tick()==101&&AvZNext::ResolvePlantHandle(current).Id()==20);
        }else{assert(old->Count()==2&&(*old)[oldIndex].Id()==10&&(*copy)[oldIndex].Id()==10);}
        AvZNext::RequestStop();
    });
}
