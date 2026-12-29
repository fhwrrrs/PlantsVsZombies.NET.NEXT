// QA observer only. The existing independent ordinary strategy is unchanged.
#include <avz.h>
#include <cassert>
namespace {
struct RoundObserver:AStateHook {
    bool entered=false;
    void _EnterFight()override{
        assert(!entered&&AvZNext::Hidden()&&AGetMainObject()->Scene()==3);
        entered=true;
        std::cerr<<"FE-HOOK enter observed native wave="<<ANowWave()<<" tick="<<AGetMainObject()->GameClock()<<"\n";
    }
    void _ExitFight()override{
        assert(entered&&AvZNext::ObservedFightExitReason()=="survival-transition");
        bool unavailable=false;
        try{(void)AGetMainObject();}catch(const std::logic_error&){unavailable=true;}
        assert(unavailable);
        std::cerr<<"FE-HOOK exit confirmed same-board survival transition\n";
    }
} observer;
}
