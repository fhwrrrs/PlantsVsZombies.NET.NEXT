// Independent read-only ordinary observer. All ice/coffee are real player
// actions in the surrounding test; this worker performs no game commands.
#include <avz.h>
#include <stdexcept>
#include <iostream>
namespace {
int chosen=-1,firstTick=-1,age=-1,slow=-1,freeze=-1;
void observe(){
    int now=AGetMainObject()->GameClock();
    for(auto& z:aAliveZombieFilter){
        if(z.FreezeCountdown()<=0||z.SlowCountdown()<=0)continue;
        if(chosen<0){
            chosen=z.Id();firstTick=now;age=z.ExistTime();slow=z.SlowCountdown();freeze=z.FreezeCountdown();
            std::cerr<<"ZDETAIL LIVE first "<<chosen<<" "<<now<<" "<<age<<" "<<slow<<" "<<freeze<<" "<<z.FixationCountdown()<<'\n';
        }
        if(z.Id()!=chosen||now-firstTick<15)continue;
        int elapsed=now-firstTick;
        if(z.ExistTime()-age!=elapsed||slow-z.SlowCountdown()!=elapsed||freeze-z.FreezeCountdown()!=elapsed)
            throw std::runtime_error("ordinary timer progression mismatch");
        std::cerr<<"ZDETAIL LIVE second "<<chosen<<" "<<now<<" "<<z.ExistTime()<<" "<<z.SlowCountdown()<<" "<<z.FreezeCountdown()<<" "<<z.FixationCountdown()<<'\n';
        AvZNext::RequestStop();return;
    }
}
}
void AScript(){AConnect([]{return true;},[]{observe();});}
