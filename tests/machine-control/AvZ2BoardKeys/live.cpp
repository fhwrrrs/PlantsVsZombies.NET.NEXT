// Authored game action callback QA, not an external script.
#include <avz.h>
#include <cassert>
#include <iostream>
#include <cmath>
static int kc=0,pc=0;static long long id=0;
void AScript(){
#if defined(QA_ROOF)
    ASelectCards({AFLOWER_POT,ASUN_SHROOM,AICE_SHROOM,APEASHOOTER,ABLOVER,AFUME_SHROOM,APLANTERN,APUMPKIN,AWALL_NUT,AM_ICE_SHROOM},1);
#else
    ASelectCards({APUFF_SHROOM,ASUN_SHROOM,AICE_SHROOM,ALILY_PAD,ABLOVER,AFUME_SHROOM,APLANTERN,APUMPKIN,AWALL_NUT,AM_ICE_SHROOM},1);
#endif
    AConnect('k',[]{++kc;std::cerr<<"KEYQA K callback "<<AGetMainObject()->GameClock()<<'\n';if(kc==1){
#if defined(QA_MOUSE)
        assert(AMouseRow()==1&&std::abs(AMouseCol()-4.0f)<.03f);
#if defined(QA_ROOF)
        ACard(AFLOWER_POT,AMouseRow(),AMouseCol());
#else
        ACard(APUFF_SHROOM,AMouseRow(),AMouseCol());
#endif
#else
        ACard(APUFF_SHROOM,1,4);
#endif
id=AvZNext::LastRequestId();}
#if defined(QA_MOUSE)
        else{assert(AMouseRow()==2&&std::abs(AMouseCol()-7.25f)<.03f);}
#endif
    });
    AConnect('P',[]{++pc;std::cerr<<"KEYQA P callback "<<AGetMainObject()->GameClock()<<'\n';
#if defined(QA_MOUSE)
        bool missing=false;try{(void)AMouseRow();}catch(const std::domain_error&){missing=true;}assert(missing);
#endif
    });
    AConnect([]{return AGetMainObject()->GameClock()>=60;},[]{assert(kc==2&&pc==1);
#if defined(QA_MOUSE)
        bool outside=false;try{(void)AMouseCol();}catch(const std::logic_error&){outside=true;}assert(outside);
#endif
        auto ack=AvZNext::Ack(id);assert(ack&&ack->result=="planted");AvZNext::RequestStop();});
}
