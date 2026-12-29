#include <dsl/shorthand.h>
#include <cassert>
void AScript(){
    assert((AvZNext::Dsl::Cards("IINAW LPccc")==std::vector<int>{AICE_SHROOM,AM_ICE_SHROOM,ADOOM_SHROOM,ACHERRY_BOMB,ASQUASH,ALILY_PAD,APUMPKIN,APUFF_SHROOM,AFLOWER_POT,ASCAREDY_SHROOM}));
    ASetZombies("普杆舞车豚 丑气矿篮偷 红");
    ASelectCards("IINAW LPccc",1);
    AConnect([]{return true;},[id=0LL]()mutable{
        assert(AGetMainObject()->SeedArray().Count()==10);
        if(!id){ACard(APUFF_SHROOM,1,4);id=AvZNext::LastRequestId();return;}
        if(auto* p=AvZNext::Ack(id)){assert(p->result=="planted");AvZNext::RequestStop();}
    });
}
