#include <avz.h>
#include <cassert>
#include <iostream>
namespace {long long card=0;int observed=0,selected=-1,last=-1;}
void AScript(){AConnect([]{return true;},[]{
    if(!card){assert(AGetMainObject()->Sun()==150);ACard(APEASHOOTER,3,1);card=AvZNext::LastRequestId();assert(card);return;}
    auto r=AvZNext::Ack(card);if(!r)return;assert(r->result=="planted");
    for(auto& z:aAliveZombieFilter){
        if(z.Type()!=AZOMBIE||!z.HasHorizontalGeometry())continue;
        if(selected<0)selected=z.Id();
        if(z.Id()!=selected)continue;
        auto tick=AGetMainObject()->GameClock();assert(tick>last);last=tick;
        assert(z.AttackWidth()==20&&z.AttackAbscissa()==50&&z.BulletAbscissa()==36&&z.HurtWidth()==42);
        std::cerr<<"ZGEOMCPP "<<tick<<' '<<z.Id()<<' '<<z.AttackAbscissa()<<' '<<z.AttackWidth()<<' '<<z.BulletAbscissa()<<' '<<z.HurtWidth()<<' '<<z.EffectiveAttackLeft()<<' '<<z.EffectiveAttackWidth()<<' '<<z.EffectiveHurtLeft()<<' '<<z.EffectiveHurtWidth()<<'\n';
        if(++observed>=40){assert(AvZNext::Pending()==0);AvZNext::RequestStop();}return;
    }
});}
