#include <avz.h>
#include <cassert>
#include <iostream>
#ifndef QA_LOW
#define QA_LOW 0
#endif
namespace { APlantFixer nuts,shells,garlic;bool started=false,coffee=false;long long staleCoffee=0;int originalGarlic=-1,oldNut=-1,oldShell=-1; }
void AScript(){
    if constexpr(QA_LOW)aItemCollector.Stop();
    try{APlantFixer invalid;invalid.Start(ACHERRY_BOMB);assert(false);}catch(const std::invalid_argument&){}
    AConnect([]{return !started&&AGetPlantPtr(2,3,AWALL_NUT)&&AGetPlantPtr(2,4,APUMPKIN)&&AGetPlantPtr(6,2,AGARLIC);},[]{
        started=true;
        auto* n=AGetPlantPtr(2,3,AWALL_NUT);auto* p=AGetPlantPtr(2,4,APUMPKIN);auto* g=AGetPlantPtr(6,2,AGARLIC);
        assert(n&&p&&g&&n->Hp()==100&&p->Hp()==100&&g->Hp()==100);
        oldNut=n->Id();oldShell=p->Id();originalGarlic=g->Id();
        nuts.Start(AWALL_NUT,{{2,3}},150);shells.Start(APUMPKIN,{{2,4}},150);garlic.Start(AGARLIC,{{6,2}},150);
        aIceFiller.Start({{1,1}});aIceFiller.SetTempPositions({{5,1}});aIceFiller.SetIceSeedList({AICE_SHROOM,AM_ICE_SHROOM});
    });
    if constexpr(QA_LOW)AConnect([]{return started&&AGetMainObject()->GameClock()>=4000;},[]{
        assert(nuts.Status().completed==0&&shells.Status().completed==0&&aIceFiller.Status().completed==0);
        assert(AGetMainObject()->Sun()==25&&AGetPlantPtr(2,3,AWALL_NUT)->Id()==oldNut&&AGetPlantPtr(2,4,APUMPKIN)->Id()==oldShell);
        assert(AGetPlantPtr(2,3,AWALL_NUT)->Hp()==100&&AGetPlantPtr(2,4,APUMPKIN)->Hp()==100);
        assert(AGetPlantPtr(6,2,AGARLIC)->Id()==originalGarlic&&!AGetPlantPtr(5,1,AICE_SHROOM)&&!AGetPlantPtr(1,1,AICE_SHROOM));
        nuts.Stop();shells.Stop();garlic.Stop();aIceFiller.Stop();AvZNext::RequestStop();
        std::cerr<<"MAINTQA low budget no plant/coffee/shovel and original identities preserved\n";
    });
    AConnect([]{return !QA_LOW&&!coffee&&ANowWave()>=1&&nuts.Status().completed==1&&shells.Status().completed==1;},[]{
        auto* a=AGetPlantPtr(1,1,AICE_SHROOM);auto* b=AGetPlantPtr(5,1,AICE_SHROOM);
        if(!a||!b||!a->IsSleeping()||!b->IsSleeping()||AvZNext::Pending())return;
        assert(AGetPlantPtr(2,3,AWALL_NUT)->Hp()>100&&AGetPlantPtr(2,4,APUMPKIN)->Hp()>100);
        assert(AGetPlantPtr(2,4,APEASHOOTER));
        assert(AGetPlantPtr(6,2,AGARLIC)->Id()==originalGarlic&&AGetPlantPtr(6,2,AGARLIC)->Hp()==100);
        assert(garlic.Status().completed==0&&garlic.Status().phase=="unavailable");
        std::cerr<<"MAINTQA repaired original identities "<<oldNut<<" "<<oldShell<<" current "<<AGetPlantPtr(2,3,AWALL_NUT)->Id()<<" "<<AGetPlantPtr(2,4,APUMPKIN)->Id()<<'\n';
        if(!staleCoffee){staleCoffee=AvZNext::Detail::r().emitCoffee({5,1},AICE_SHROOM,b->Id()+123456);return;}
        auto* stale=AvZNext::Ack(staleCoffee);if(!stale)return;assert(stale->result=="coffee-replaced");
        aIceFiller.Coffee();coffee=aIceFiller.Status().phase=="coffee-pending";
    });
    AConnect([]{return coffee&&!AGetPlantPtr(5,1,AICE_SHROOM)&&aIceFiller.Status().completed==3&&AvZNext::Pending()==0;},[]{
        auto* ice=AGetPlantPtr(1,1,AICE_SHROOM);assert(ice&&ice->IsSleeping());
        assert(AGetPlantPtr(2,4,APEASHOOTER));
        std::cerr<<"MAINTQA ordinary first aid verified, unsupported garlic kept, temporary ice naturally consumed"<<'\n';
        nuts.Stop();shells.Stop();garlic.Stop();aIceFiller.Stop();AvZNext::RequestStop();
    });
}
