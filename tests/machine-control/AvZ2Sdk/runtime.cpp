// Own deterministic script used only with the fake wire frames in test_runtime.py.
#include <avz.h>
#include <cassert>

void AScript(){
    static int conditions=0,lead=0,exact=0;
    static long long plantId=0,shovelId=0;
    AConnect(ATime(1,-1),[]{assert(ANowTime(1)==-1);++lead;});
    AConnect(ATime(1,0),[]{assert(ANowTime(1)==0);++exact;});
    AConnect(ATime(1,1),[]{assert(false&&"missed exact observed frame must not replay");});
    AConnect([]{return true;},[]{
        ++conditions;
        assert(AGetMainObject()->Scene()==2);
        assert(AGetMainObject()->Rows()==6);
        assert(AGetSeedIndex(ASUNFLOWER)==0);
        assert(AGetSeedIndex(AM_ICE_SHROOM)==1);
        assert(AvZNext::RemainingCooldown(AM_ICE_SHROOM)==300);
        assert(!AAliveFilter<AZombie>([](AZombie* z){return z->Type()==AZOMBIE&&z->Row()==2&&z->Abscissa()==500.0f&&z->Hp()==200;}).Empty());
        int count=0;
        for(auto& p:aAlivePlantFilter){assert(p.Row()==2&&p.Col()==0&&p.Type()==APEASHOOTER);++count;}
        assert(count==1&&AGetPlantPtr(3,1,APEASHOOTER)&&AGetPlantIndex(3,1)==0);
    });
    const int preserved=7;
    ACoLaunch([preserved]() -> ACoroutine {
        assert(preserved==7); // closure is still alive after AScript registration returned
        co_await []{return AGetMainObject()->Sun()>=100&&AIsSeedUsable(ASUNFLOWER);};
        assert(ANowTime(1)==0);
        ACard(ASUNFLOWER,3,2);plantId=AvZNext::LastRequestId();
        co_await []{return AvZNext::Ack(plantId)!=nullptr;};
        const auto* planted=AvZNext::Ack(plantId);assert(planted->result=="planted"&&planted->observedTick==101);
        co_await ANowDelayTime(2);
        assert(ANowTime(1)==5); // delay fires at first observed frame at/after deadline, not fake tick 104
        AShovel(3,2,ASUNFLOWER);shovelId=AvZNext::LastRequestId();
        co_await []{return AvZNext::Ack(shovelId)!=nullptr;};
        assert(AvZNext::Ack(shovelId)->result=="shoveled");
        assert(conditions==5&&lead==1&&exact==1&&AvZNext::MissedTimes()==1);
        AvZNext::RequestStop();
    });
}
