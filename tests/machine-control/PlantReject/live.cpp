#include <avz.h>
#include <cassert>
#include <iostream>
namespace {int phase=0,expired=0;long long request=0;bool firstFrame=true;
void issue(APlantType type,int row,int col,int expected){
    const int observed=AAsm::GetPlantRejectType(type,row-1,col-1);
    std::cerr<<"PLANTREJECT phase="<<phase<<" tick="<<AGetMainObject()->GameClock()<<" type="<<type<<" row="<<row<<" col="<<col<<" prediction="<<observed<<"\n";
    assert(observed==expected&&AIsSeedUsable(type));
    ACard(type,row,col);request=AvZNext::LastRequestId();
}
}
void AScript(){
    aItemCollector.Stop();
    AConnect([]{return true;},[]{
        if(firstFrame){firstFrame=false;return;} // let initial collector OFF be acknowledged independently
        if(request){
            auto a=AvZNext::Ack(request);if(!a)return;
            std::cerr<<"PLANTREJECT ack "<<a->result<<" tick="<<a->observedTick<<"\n";
            if(a->result=="expired-observation"){assert(++expired<=8);request=0;return;}
            switch(phase){
            case 0: assert(a->result=="illegal-cell:NotOnWater");break;
            case 1: assert(a->result=="illegal-cell:OnlyInPool");break;
            case 2:
                assert(a->result=="planted");
                if(AGetPlantIndex(3,5,ALILY_PAD)<0)return;
                break;
            case 3:
                assert(a->result=="planted");
                if(AGetPlantIndex(3,5,APEASHOOTER)<0)return;
                break;
            case 4: assert(a->result=="illegal-cell:NotHere");break;
            default:assert(false);
            }
            request=0;++phase;
        }
        if(AvZNext::Pending()!=0)return;
        assert(AAsm::GetPlantRejectType(ACOFFEE_BEAN,5,9)==AAsm::NOT_HERE);
        switch(phase){
        case 0:issue(APEASHOOTER,3,5,AAsm::NOT_ON_WATER);break;
        case 1:issue(ALILY_PAD,1,5,AAsm::ONLY_IN_POOL);break;
        case 2:issue(ALILY_PAD,3,5,AAsm::NIL);break;
        case 3:issue(APEASHOOTER,3,5,AAsm::NIL);break;
        case 4:issue(ASUNFLOWER,3,5,AAsm::NOT_HERE);break;
        case 5:
            assert(AGetMainObject()->Sun()==1375&&AGetPlantIndex(3,5,APEASHOOTER)>=0&&AvZNext::Pending()==0);
            AvZNext::RequestStop();break;
        }
    });
}
