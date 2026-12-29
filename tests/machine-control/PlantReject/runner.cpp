#include <avz.h>
#include <cassert>
#include <cstdlib>
// Independent syntax/use fixture, not copied external source.
void AScript(){
    assert(AAsm::GetPlantRejectType(APEASHOOTER,0,0)==AAsm::UNAVAILABLE);
    AConnect([]{return true;},[]{
        static_assert(AAsm::NIL==0&&AAsm::NOT_HERE==1&&AAsm::NEEDS_POT==5&&AAsm::NOT_ON_WATER==11&&AAsm::NEEDS_SLEEPING==13);
        assert(AAsm::GetPlantRejectType(APEASHOOTER,-1,0)==AAsm::NOT_HERE);
        assert(AAsm::GetPlantRejectType(APEASHOOTER,0,9)==AAsm::NOT_HERE);
        assert(AAsm::GetPlantRejectType(ACOFFEE_BEAN,0,0)==AAsm::UNAVAILABLE);
        if(std::getenv("PVZ_AVZ2_PLANT_REJECT")){
            assert(AAsm::GetPlantRejectType(APEASHOOTER,0,0)==AAsm::NIL);
            assert(AAsm::GetPlantRejectType(APEASHOOTER,2,0)==AAsm::NOT_ON_WATER);
            assert(AAsm::GetPlantRejectType(APEASHOOTER,0,4)==AAsm::UNAVAILABLE);
            assert(AAsm::GetPlantRejectType(ALILY_PAD,0,0)==AAsm::ONLY_IN_POOL);
            assert(AAsm::GetPlantRejectType(ALILY_PAD,2,0)==AAsm::NIL);
        }else{
            assert(AAsm::GetPlantRejectType(APEASHOOTER,0,0)==AAsm::UNAVAILABLE);
        }
        AvZNext::RequestStop();
    });
}
