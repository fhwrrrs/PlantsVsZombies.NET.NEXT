#include <avz.h>
#include <cassert>
#include <cstdlib>
#include <string_view>

namespace {
int calls=0,finished=0;
ATickRunner runner;

std::string_view mode(){
    const char* m=std::getenv("TEST_LIMITS_MODE");
    return m?m:"";
}
int tick(){return AGetMainObject()->GameClock();}
void completed(int n){
    for(int i=0;i<n;++i) ACoLaunch([]() -> ACoroutine {++calls;++finished;co_return;});
}
void suspended(int n){
    for(int i=0;i<n;++i) ACoLaunch([]() -> ACoroutine {
        ++calls;
        co_await []{return tick()>=50;};
        ++finished;
    });
}

AOnBeforeTick({
    if(mode()=="complete"&&tick()==11) completed(96);
    if(mode()=="complete"&&tick()==12){assert(calls==192&&finished==192);AvZNext::RequestStop();}
    if(mode()=="active"&&tick()==11) suspended(1);
    if(mode()=="cancel"&&tick()==11) completed(128);
    if(mode()=="cancel"&&tick()==12){assert(calls==129&&finished==128);AvZNext::RequestStop();}
    if(mode()=="stop-drain"&&tick()==10){
        ACard(APEASHOOTER,1,1);
        AvZNext::RequestStop();
    }
    if(mode()=="op-budget"&&tick()==10)
        for(int i=0;i<17;++i) ACard(APEASHOOTER,1,1);
    if(mode()=="pending-budget")
        for(int i=0;i<16;++i) ACard(APEASHOOTER,1,1);
});
AOnAfterTick({
    if(mode()=="complete"&&tick()==10) completed(96);
    if(mode()=="active"&&tick()==10) suspended(128);
    if(mode()=="same-phase"&&tick()==10) completed(129);
    if(mode()=="cancel"&&tick()==10) runner.Stop();
});
}
void AScript(){
    if(mode()=="cancel"){
        runner.Start([]() -> ACoroutine {
            ++calls;
            co_await []{return tick()>=50;};
            ++finished;
        });
    }
}
