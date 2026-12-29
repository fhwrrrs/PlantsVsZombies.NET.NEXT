#include <avz.h>
#include <cassert>
namespace {
struct Adventure:AStateHook {
    ATickRunner runner;
    int observed=0,planted=0,exact=0;
    bool attemptedScheduled=false,waitingScheduled=false;
    long long pending=0;
    void _EnterFight()override{
        assert(!pending&&AGetMainObject()->Rows()==5);
        assert(AGetMainObject()->Sun()==150&&ANowWave()==0);
        std::cerr<<"HOOKQA ENTER tick="<<AGetMainObject()->GameClock()<<"\n";
        runner.Start([this]{
            ++observed;
            if(pending){
                auto* ack=AvZNext::Ack(pending);
                if(!ack)return;
                if(ack->result=="planted"){
                    ++planted;
                    if(waitingScheduled)++exact;
                }
                pending=0;waitingScheduled=false;
            }
            if(!AIsSeedUsable(APEASHOOTER)||AGetMainObject()->Sun()<100||planted>=6)return;
            for(int col:{1,3,5,2,4,6}){
                if(AGetPlantIndex(3,col,APEASHOOTER)>=0)continue;
                auto w=ANowWave();
                auto rel=w>0?ANowTime(w):INT_MIN;
                if(planted>0&&exact==0&&rel>=0&&rel<20000){
                    pending=AvZNext::ScheduleCard(ATime(w,rel+100),APEASHOOTER,3,col);
                    attemptedScheduled=true;waitingScheduled=true;
                }else{
                    ACard(APEASHOOTER,3,col);pending=AvZNext::LastRequestId();
                }
                break;
            }
        });
    }
    void _ExitFight()override{
        if(pending){
            auto* ack=AvZNext::Ack(pending);assert(ack);
            if(ack->result=="planted"){++planted;if(waitingScheduled)++exact;}
        }
        assert(runner.IsStopped()&&observed>0&&planted>=2&&attemptedScheduled&&exact>0);
        assert(AvZNext::ObservedFightExitReason()=="completed"||AvZNext::ObservedFightExitReason()=="board-departed");
        bool rejected=false;try{(void)AGetMainObject();}catch(const std::logic_error&){rejected=true;}
        assert(rejected);
        std::cerr<<"HOOKQA EXIT "<<AvZNext::ObservedFightExitReason()<<" ticks="<<observed<<" planted="<<planted<<" exact="<<exact<<"\n";
    }
} adventure;
}
#ifndef AVZ7_ORIGINAL_TUTORIAL
void AScript(){}
#endif
