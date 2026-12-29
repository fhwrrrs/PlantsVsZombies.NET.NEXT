#include <avz.h>
#include <cassert>
void AScript(){
    const int captured=73;
    AConnect(ATime(1,0),[captured]() -> ACoroutine {
        assert(captured==73&&ANowTime(1)==0);
        co_await 1;
        assert(ANowTime(1)==2);
        co_await ATime(1,3);
        assert(ANowTime(1)==3&&AvZNext::MissedTimes()==1);
        AvZNext::RequestStop();
    });
    AConnect(ATime(1,0),[]() -> ACoroutine {
        co_await ATime(1,1);
        assert(false&&"missed coroutine time must not run");
    });
}
