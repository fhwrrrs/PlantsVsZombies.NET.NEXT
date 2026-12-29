// Independent SDK regression: execute actual scheduler against synthetic frames.
#include <avz.h>
#include <cassert>
#include <memory>
#include <vector>
namespace {
ATickRunner runner, nested;
ATimeConnectHandle handle;
std::vector<int> sessionTicks,started,finished,direct;
int missed=0,converted=0;
struct Truthy {bool value;operator bool() const{return value;}};
bool registered=false;
std::weak_ptr<int> lease;
int nestedResumes=0;
int tick(){return AGetMainObject()->GameClock();}
}
void AScript(){
    ATimeConnectHandle empty;
    assert(!empty && empty.IsStopped());
    handle=AConnect(ATime(1,1),[]{
        assert(registered);
        sessionTicks.push_back(tick());
        return sessionTicks.size()<3;
    });
    assert(handle && !handle.IsStopped());
    auto canceled=AConnect(ATime(1,2),[]{assert(false);return false;});
    canceled.Stop();
    AConnect(ATime(1,3),[&]{++missed;return false;});
    AConnect(ATime(1,6),[]{++converted;return Truthy{false};});
    {
        auto resource=std::make_shared<int>(7);
        lease=resource;
        runner.Start([resource]() -> ACoroutine {
            assert(registered&&*resource==7);
            started.push_back(tick());
            runner.Pause(); // no further launch, existing work remains live
            co_await 2;
            finished.push_back(tick());
        });
    }
    nested.Start([]() -> ACoroutine {
        nested.Pause();
        co_await []{
            if(tick()<11)return false;
            ACoLaunch([]() -> ACoroutine {co_await 10;++nestedResumes;});
            nested.Stop();
            return true;
        };
        assert(false&&"A suspended runner canceled by its predicate must not resume");
    });
    ACoFunctor f([]() -> ACoroutine {direct.push_back(tick()); co_await 1;direct.push_back(tick());});
    auto copied=f;
    AConnect(ATime(1,0),copied);
    AConnect([]{return true;},[]{
        if(tick()==14){runner.GoOn();}
        if(tick()==15){runner.Stop();assert(runner.IsStopped());}
        if(tick()==17){
            assert((sessionTicks==std::vector<int>{11,12,14}));
            assert((started==std::vector<int>{10,14}));
            assert((finished==std::vector<int>{12})); // Stop cancels pending second coroutine
            assert((direct==std::vector<int>{10,11}));
            assert(missed==0&&converted==1&&AvZNext::MissedTimes()==1);
            assert(handle&&handle.IsStopped()&&lease.expired());
            assert(nested.IsStopped()&&nestedResumes==0);
            AvZNext::RequestStop();
        }
    },ATickRunner::ONLY_FIGHT,-20);
    registered=true;
}
