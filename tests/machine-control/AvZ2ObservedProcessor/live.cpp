// Independent public data test, not the external Processor implementation.
#include <avz.h>
#include <cassert>
#include <iostream>
namespace {int negative=0,positive=0;}
void AScript(){
    auto profile=AvZNext::ClassifyPublicPreview();assert(profile&&*profile==AvZNext::PublicLevelProfile::White);
    ASelectCards({ASUNFLOWER,ALILY_PAD,AKERNEL_PULT,ACOB_CANNON,ACOFFEE_BEAN,AICE_SHROOM,AM_ICE_SHROOM,APEASHOOTER,AWALL_NUT});
    AConnect([]{return ANowWave()>=1;},[]{
        assert(!AvZNext::CurrentAttackOverlap(-1,-1));
        assert(!AvZNext::CurrentVisibleGigaHpByRow(0)&&!AvZNext::CurrentVisibleGigaPeakRow({}));
        assert(AvZNext::CurrentVisibleGigaHpByRow(1)==0&&!AvZNext::CurrentVisibleGigaPeakRow({1,2,3,4,5,6}));
        for(auto& z:aAliveZombieFilter){
            if(z.Type()!=AZOMBIE)continue;
            for(auto& p:aAlivePlantFilter){
                if(p.Type()!=AWALL_NUT||p.Row()!=z.Row())continue;
                auto rect=p.ObservedHorizontalDefense();assert(rect&&z.HasHorizontalGeometry());
                auto o=AvZNext::CurrentAttackOverlap(z.Id(),p.Id());assert(o&&o->sameRow&&o->nativeMinimumOverlap==20);
                int expected=std::min(z.EffectiveAttackLeft()+z.EffectiveAttackWidth(),rect->effectiveDefenseLeft+rect->effectiveDefenseWidth)-std::max(z.EffectiveAttackLeft(),rect->effectiveDefenseLeft);
                assert(o->signedHorizontalOverlap==expected&&o->HorizontalCriterionMet()==(expected>=20));
                if(expected<0)++negative;
                if(expected>=20)++positive;
            }
        }
        if(negative>=10&&positive>=10){std::cerr<<"PROCESSORQA visible current overlap samples "<<negative<<' '<<positive<<'\n';AvZNext::RequestStop();}
    });
}
