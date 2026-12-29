#include <dsl/shorthand.h>
#include <cassert>
#ifndef QA_WAVE
#define QA_WAVE 1
#endif
#ifndef QA_LENGTH
#define QA_LENGTH 1127
#endif
#ifndef QA_ABORT
#define QA_ABORT 0
#endif
static int anchor=-1; [[maybe_unused]] static int negative=-1;
void AScript(){
    assert(AvZNext::PrivateStartupRound()==0);
    AvZNext::DeclarePrivateScopedMods(0);
    ASetWavelength({ATime{QA_WAVE,QA_LENGTH}});
    ASelectCards({APEASHOOTER,ASUNFLOWER,APUFF_SHROOM,ALILY_PAD,AWALL_NUT,APUMPKIN,AICE_SHROOM,AM_ICE_SHROOM,ACOFFEE_BEAN},1);
    OnWave(QA_WAVE) []{
        anchor=AGetMainObject()->GameClock();
        std::cerr<<"WAVELENGTHQA anchor "<<QA_WAVE<<' '<<anchor<<'\n';
    };
#if QA_ABORT
    AConnect(ATime(QA_WAVE,10),[]{assert(anchor>=0);AvZNext::RequestStop();});
#else
    AConnect(ATime(QA_WAVE+1,-375),[]{
        negative=AGetMainObject()->GameClock();
        assert(anchor>=0&&negative==anchor+QA_LENGTH-375);
        std::cerr<<"WAVELENGTHQA actual private lead "<<negative<<'\n';
    });
    OnWave(QA_WAVE+1) []{
        int next=AGetMainObject()->GameClock();
        assert(anchor>=0&&next-anchor==QA_LENGTH&&negative>=0&&next-negative==375);
        std::cerr<<"WAVELENGTHQA actual interval "<<QA_WAVE<<' '<<anchor<<' '<<next<<' '<<next-anchor<<'\n';
        AvZNext::RequestStop();
    };
#endif
}
