#include <avz.h>
#include <cassert>
#include <iomanip>
void AScript(){
    AConnect([]{return true;},[previous=std::optional<AAnimation>{},start=-1,oldJack=-1,oldSlow=-1,oldButter=-1,oldFreeze=-1]()mutable{
        auto rows=AvZNext::PrivateCurrentZombieArray();if(rows.empty())return;
        const int tick=AGetMainObject()->GameClock();
        assert(rows.size()==5&&AAliveFilter<AZombie>().begin()==AAliveFilter<AZombie>().end());
        if(start<0)start=tick;
        if(previous){bool rejected=false;try{(void)previous->CirculationRate();}catch(const std::runtime_error&){rejected=true;}assert(rejected);}
        for(const auto& z:rows){
            assert(z.HasDetails()&&z.Abscissa()>1000&&z.HurtWidth()>0);
            const auto rate=z.AnimationPtr().CirculationRate();
            if(z.Type()==AJACK_IN_THE_BOX_ZOMBIE){assert(z.State()==15&&z.StateCountdown()>100);
                if(oldJack>=0)assert(z.StateCountdown()==oldJack-1);
                oldJack=z.StateCountdown();previous=z.AnimationPtr();}
            if(z.Type()==AZOMBIE){assert(z.SlowCountdown()>0);if(oldSlow>=0)assert(z.SlowCountdown()==oldSlow-1);oldSlow=z.SlowCountdown();}
            if(z.Type()==AFOOTBALL_ZOMBIE){assert(z.FixationCountdown()>0);if(oldButter>=0)assert(z.FixationCountdown()==oldButter-1);oldButter=z.FixationCountdown();}
            if(z.Type()==ABUCKETHEAD_ZOMBIE){assert(z.FreezeCountdown()>0);if(oldFreeze>=0)assert(z.FreezeCountdown()==oldFreeze-1);oldFreeze=z.FreezeCountdown();}
            std::cerr<<std::setprecision(9)<<"DETAILQA "<<tick<<' '<<z.Id()<<' '<<z.Type()<<' '<<z.State()<<' '<<z.StateCountdown()<<' '<<z.SlowCountdown()<<' '<<z.FreezeCountdown()<<' '<<z.FixationCountdown()<<' '<<z.Ordinate()<<' '<<rate<<' '<<z.AttackAbscissa()<<' '<<z.AttackWidth()<<' '<<z.BulletAbscissa()<<' '<<z.HurtWidth()<<'\n';
        }
        if(tick-start==4){assert(oldJack>0&&oldSlow>0&&oldButter>0&&oldFreeze>0);AvZNext::RequestStop();}
    });
}
