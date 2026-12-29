#include <avz.h>
#include <cassert>
#include <vector>
namespace {
std::vector<int>& phases(){static std::vector<int> v;return v;}
struct Early:AOrderedStateHook<-2>{
    void _BeforeScript()override{phases().push_back(10);}
    void _AfterScript()override{phases().push_back(30);}
    void _EnterFight()override{phases().push_back(40);}
    void _BeforeTick()override{phases().push_back(60);}
    void _AfterTick()override{phases().push_back(80);}
    void _ExitFight()override{phases().push_back(90);}
} early;
struct Late:AStateHook {
    ATickRunner runner;
    int ticks=0;
    void _BeforeScript()override{phases().push_back(11);}
    void _AfterScript()override{phases().push_back(31);}
    void _EnterFight()override{
        assert(AGetMainObject()->GameClock()==5);
        assert(AQQ_16==ABALLOON_ZOMBIE&&AHY_32==AGIGA_GARGANTUAR);
        assert(aAliveSeedFilter.Size()==1);
        auto seed=AGetMainObject()->SeedArray()+AGetCardIndex(APEASHOOTER);
        assert(seed->CardType()==APEASHOOTER&&seed->CanPickUp());
        phases().push_back(41);
        bool rejected=false;try{AStateHook dynamic;}catch(const std::logic_error&){rejected=true;}
        assert(rejected);
        assert(__AMoveToTop(std::vector<int>{4,3,2,1,2},{2,5})==std::vector<int>({2,5,4,3,1}));
        runner.Start([this]{
            ++ticks;phases().push_back(70);
            if(ticks==1)assert(AvZNext::ScheduleCard(ATime(1,20),APEASHOOTER,3,2)==1);
        });
    }
    void _BeforeTick()override{phases().push_back(61);}
    void _AfterTick()override{phases().push_back(81);}
    void _ExitFight()override{
        phases().push_back(91);
        assert(ticks==2&&runner.IsStopped());
        assert(AvZNext::ObservedFightExitReason()=="survival-transition");
        assert(AvZNext::Ack(1)&&AvZNext::Ack(1)->result=="cancelled-state-changed");
        bool unavailable=false;try{(void)AGetMainObject();}catch(const std::logic_error&){unavailable=true;}
        assert(unavailable);
        assert(phases()==std::vector<int>({10,11,20,30,31,40,41,60,61,70,80,81,
                                          60,61,70,80,81,90,91}));
        std::cerr<<"HOOKQA true departure with final actual ack, cleanup and stable priority\n";
    }
} late;
}
void AScript(){phases().push_back(20);}
