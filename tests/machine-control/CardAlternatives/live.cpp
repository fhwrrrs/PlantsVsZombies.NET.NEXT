#include <avz.h>
#include <cassert>
#include <iostream>
#include <vector>
namespace {
int phase=0,expired=0;long long pending=0;
void observe(){
    if(pending){
        auto* ack=AvZNext::Ack(pending);
        if(!ack)return;
        auto result=ack->result;auto tick=ack->observedTick;pending=0;
        if(result=="expired-observation"){if(++expired>8)throw std::runtime_error("observation retry bound");return;}
        auto expected=phase==1?"no-legal-alternative":"planted";
        if(result!=expected)throw std::runtime_error("unexpected native cardany result "+result);
        std::cerr<<"CARDANY REAL phase="<<phase<<" ack="<<result<<" tick="<<tick<<'\n';
        switch(phase){
            case 0:assert(AGetPlantPtr(1,6,APEASHOOTER)!=nullptr&&AGetPlantPtr(3,5,APEASHOOTER)==nullptr);break;
            case 1:assert(AGetPlantPtr(3,5,ASUNFLOWER)==nullptr&&AGetPlantPtr(1,3,ASUNFLOWER)==nullptr);break;
            case 2:assert(AGetPlantPtr(3,5,ALILY_PAD)!=nullptr);break;
            case 3:assert(AGetPlantPtr(3,5,AKERNEL_PULT)!=nullptr&&AGetPlantPtr(4,5,AKERNEL_PULT)==nullptr);break;
        }
        if(++phase==4){AvZNext::RequestStop();return;}
    }
    // Wait for default-collector stop to complete before normal planting.
    if(AvZNext::Pending()!=0)return;
    switch(phase){
        case 0:if(!AIsSeedUsable(APEASHOOTER))return;ACard(APEASHOOTER,{{3,5},{1,3},{1,6},{6,8}});break;
        case 1:if(!AIsSeedUsable(ASUNFLOWER))return;ACard(1,{{3,5},{1,3},{5,3}});break;
        case 2:if(!AIsSeedUsable(ALILY_PAD))return;ACard(ALILY_PAD,std::vector<APosition>{{1,5},{3,5},{4,5}});break;
        case 3:if(!AIsSeedUsable(AKERNEL_PULT))return;ACard(4,std::vector<AGrid>{{3,5},{4,5}});break;
        default:return;
    }
    pending=AvZNext::LastRequestId();
}
}
void AScript(){aItemCollector.Stop();AConnect([]{return true;},observe);}
