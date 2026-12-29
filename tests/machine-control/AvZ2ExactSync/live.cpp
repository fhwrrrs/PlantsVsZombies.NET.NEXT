// Independent own fixture: adjacent exact wave-relative callbacks issue legal native actions.
#include <avz.h>
#include <cassert>
#include <iostream>
#ifndef QA_POSITIVE
#define QA_POSITIVE 0
#endif
constexpr int offset=QA_POSITIVE?0:-1550;
constexpr int firstClock=1800+offset;
namespace {long long first=0,second=0;int firstTick=-1,secondTick=-1;}
void AScript(){
    AConnect(ATime(1,offset),[]{
        firstTick=AGetMainObject()->GameClock();assert(ANowTime(1)==offset&&firstTick==firstClock);
        assert(AIsSeedUsable(ASUNFLOWER)&&AGetPlantIndex(2,5)<0);
        ACard(ASUNFLOWER,2,5);first=AvZNext::LastRequestId();assert(first>0);
    });
    AConnect(ATime(1,offset+1),[]{
        secondTick=AGetMainObject()->GameClock();assert(ANowTime(1)==offset+1&&secondTick==firstTick+1);
        auto receipt=AvZNext::Ack(first);assert(receipt&&receipt->result=="planted");
        assert(AGetPlantIndex(2,5,ASUNFLOWER)>=0&&AIsSeedUsable(ALILY_PAD));
        ACard(ALILY_PAD,3,2);second=AvZNext::LastRequestId();assert(second>first);
    });
    AConnect([]{return second!=0&&AvZNext::Ack(second)!=nullptr;},[]{
        assert(AvZNext::Ack(second)->result=="planted");
        assert(AGetPlantIndex(3,2,ALILY_PAD)>=0&&AGetMainObject()->GameClock()==secondTick+1);
        std::cerr<<"EXACTSYNC callbacks "<<firstTick<<" "<<secondTick<<" then actual state "<<AGetMainObject()->GameClock()<<"\n";
        assert(AvZNext::Pending()==0);AvZNext::RequestStop();
    });
}
