// Original self-written control script: fresh ordinary 1-1; no preset pickups.
#include <avz.h>
#include <cassert>
#include <iostream>

namespace {int phase=0; [[maybe_unused]] int initialTick=0, pausedTick=0, pausedSun=0; long long planted=0;}
void AScript(){
#ifndef DEFAULT_COLLECT
    aItemCollector.Stop(); // before the very first observed frame
    aItemCollector.GoOn(); // stopped cannot be resumed with GoOn
    assert(aItemCollector.IsStopped()&&aItemCollector.IsPaused());
    aItemCollector.SetInterval(10);
    aItemCollector.SetTypeList({4,5,6});
#endif
    AConnect([]{return true;},[]{
        const auto* b=AGetMainObject(); const auto t=b->GameClock();const auto sun=b->Sun();
        if(!phase){
            assert(sun==150&&AIsSeedUsable(APEASHOOTER));
            assert(AGetPlantIndex(3,1)<0);
            initialTick=t; ACard(APEASHOOTER,3,1);planted=AvZNext::LastRequestId();
            phase=1;return;
        }
        const auto* r=AvZNext::Ack(planted);if(!r)return;
        assert(r->result=="planted");
#ifdef DEFAULT_COLLECT
        if(sun>50&&AvZNext::Pending()==0){
            std::cerr<<"COLLECTQA default credited normal sun at tick "<<t<<" sun "<<sun<<'\n';
            AvZNext::RequestStop();
        }
#else
        if(phase==1){
            assert(sun==50&&aItemCollector.IsStopped());
            if(t-initialTick<1000||AvZNext::Pending()!=0)return;
            aItemCollector.Start();assert(!aItemCollector.IsPaused());
            phase=2;return;
        }
        if(phase==2&&sun>50&&AvZNext::Pending()==0){
            pausedTick=t;pausedSun=sun; aItemCollector.Pause();
            assert(aItemCollector.IsPaused()&&!aItemCollector.IsStopped());phase=3;return;
        }
        if(phase==3&&t-pausedTick>=900&&AvZNext::Pending()==0){
            pausedSun=sun; aItemCollector.GoOn();assert(!aItemCollector.IsPaused());
            phase=4;return;
        }
        if(phase==4&&sun>pausedSun&&AvZNext::Pending()==0){
            std::cerr<<"COLLECTQA explicit Stop/Start/Pause/GoOn credited native sun at tick "<<t<<" sun "<<sun<<'\n';
            AvZNext::RequestStop();
        }
#endif
    });
}
