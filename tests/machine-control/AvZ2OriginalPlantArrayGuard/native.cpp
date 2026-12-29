#include <avz.h>
#include <cassert>
#include <cstdlib>
void AScript(){
    AConnect([]{return true;},[old=std::optional<APlantArray>{},handle=std::optional<AvZNext::PlantObservationHandle>{},request=0LL,index=-1,pea=-1,pumpkin=-1]()mutable{
        const bool original=std::getenv("QA_ORIGINAL_PLANT_LOOKUP")!=nullptr;
        auto m=AGetMainObject();if(m->PlantArray().Count()<5)return;
        assert(AvZNext::OriginalPlantLookupActive()==original);
        auto a=m->PlantArray();
        if(!old){
            index=AGetPlantIndex(2,4,APEASHOOTER);assert(index>=0);pea=a[index].Id();pumpkin=AGetPlantPtr(2,4,APUMPKIN)->Id();
            old.emplace(a);if(original){handle.emplace(a.HandleAt(index));assert(AvZNext::ResolvePlantHandle(*handle).Id()==pea);}
            request=AvZNext::PriorityShovel(2,4,{APEASHOOTER}).value();return;
        }
        const auto* ack=AvZNext::Ack(request);if(!ack)return;assert(ack->result=="shoveled");
        assert(!AGetPlantPtr(2,4,APEASHOOTER)&&AGetPlantPtr(2,4,APUMPKIN)->Id()==pumpkin);
        assert(a[index].Id()==pumpkin); // true native dense index shifted after actual removal
        if(original){
            int failures=0;try{(void)old->Count();}catch(const std::logic_error&){++failures;}
            try{(void)(*old)[index];}catch(const std::logic_error&){++failures;}
            try{(void)AvZNext::ResolvePlantHandle(*handle);}catch(const std::logic_error&){++failures;}
            assert(failures==3);
            auto now=a.HandleAt(AGetPlantIndex(2,4,APUMPKIN));assert(now.Id()==pumpkin&&AvZNext::ResolvePlantHandle(now).Id()==pumpkin);
        }else{assert((*old)[index].Id()==pea);}
        std::cerr<<"PLANTARRAYQA "<<m->GameClock()<<" original="<<original<<" dense="<<index<<" removed="<<pea<<" now="<<a[index].Id()<<'\n';
        AvZNext::RequestStop();
    });
}
