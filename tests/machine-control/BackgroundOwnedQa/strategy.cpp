#include <avz.h>
#include <cassert>
void AScript(){
    aCobManager.SetList({{1,3},{5,3}});
    AConnect([]{return true;},[]{
        const int tick=AGetMainObject()->GameClock();
        static long long s=0,l=0,c=0,d=0;
        if(tick==250){ACard(ASUNFLOWER,2,5);s=AvZNext::LastRequestId();}
        if(tick==251){ACard(ALILY_PAD,3,2);l=AvZNext::LastRequestId();}
        if(tick==650){assert(aCobManager.Fire(4,8.869f)==0);c=AvZNext::LastRequestId();assert(aCobManager.Fire(2,7.71f)==1);d=AvZNext::LastRequestId();}
        if(tick>=1100){assert(s&&l&&c&&d);assert(AvZNext::Ack(s)->result=="planted"&&AvZNext::Ack(l)->result=="planted");assert(AvZNext::Ack(c)->result=="fired"&&AvZNext::Ack(d)->result=="fired");AvZNext::RequestStop();}
    });
}
