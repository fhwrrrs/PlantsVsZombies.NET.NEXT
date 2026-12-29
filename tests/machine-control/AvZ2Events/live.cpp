// Ordinary native test: timed bool session waits and plants after three
// observed samples. A scoped runner coroutine independently waits then plants.
#include <avz.h>
#include <cassert>
#include <iostream>
namespace {
long long flower=0,pea=0;
int calls=0,starts=0,done=0;
int first=-1,last=-1;
bool armed=false,runArmed=false;
ATickRunner runner;
int tick(){return AGetMainObject()->GameClock();}
}
void AScript(){
    AConnect([]{return !armed;},[]{
        armed=true;
        assert(AGetMainObject()->Sun()==1500&&AGetPlantIndex(1,3)>=0);
        auto h=AConnect(ANowDelayTime(10),[]{
            const int now=tick();
            if(calls==0)first=now;
            assert(now>last);last=now;++calls;
            if(calls<3||!AIsSeedUsable(ASUNFLOWER))return true;
            assert(AGetPlantIndex(2,5)<0);
            ACard(ASUNFLOWER,2,5);flower=AvZNext::LastRequestId();assert(flower>0);return false;
        });
        assert(h);
    });
    AConnect([]{return flower>0&&!runArmed&&AvZNext::Ack(flower)!=nullptr;},[]{
        assert(AvZNext::Ack(flower)->result=="planted");
        runArmed=true;
        runner.Start([]() -> ACoroutine {
            ++starts;runner.Pause();
            co_await 12;
            assert(AGetPlantIndex(2,5,ASUNFLOWER)>=0&&!AIsSeedUsable(ASUNFLOWER));
            assert(AIsSeedUsable(APEASHOOTER)&&AGetPlantIndex(2,6)<0);
            ACard(APEASHOOTER,2,6);pea=AvZNext::LastRequestId();
            co_await []{return AvZNext::Ack(pea)!=nullptr;};
            assert(AvZNext::Ack(pea)->result=="planted");++done;
            runner.Stop();
        });
    });
    AConnect([]{return done==1&&AGetPlantIndex(2,6,APEASHOOTER)>=0;},[]{
        assert(calls>=3&&first>=0&&last>first&&starts==1&&AvZNext::Pending()==0);
        assert(runner.IsStopped()&&AGetMainObject()->Sun()==1350);
        std::cerr<<"AVZ6EVENT timed session observations="<<calls<<" first="<<first<<" last="<<last<<" coroutine start="<<starts<<" done="<<done<<" sun=1350\n";
        AvZNext::RequestStop();
    });
}
