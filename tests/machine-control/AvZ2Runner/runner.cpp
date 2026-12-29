// Independent test program, linked to the actual SDK runner and fed wire frames.
// No upstream script or native game process is loaded.
#include <avz.h>
#include <cassert>
#include <string>
#include <memory>
#include <type_traits>
#include <vector>

template<class F> concept RunnerStartable=requires(ATickRunner& r,F&& f){r.Start(std::forward<F>(f));};
static_assert(RunnerStartable<void(*)()>);
static_assert(RunnerStartable<ACoroutine(*)()>); // Phase6 scoped coroutine runner
static_assert(!std::is_copy_constructible_v<ATickRunner>);
static_assert(!std::is_move_constructible_v<ATickRunner>);
static_assert(ATickRunner::ONLY_FIGHT==0&&ATickRunner::GLOBAL==1&&
              ATickRunner::AFTER_INJECT==2&&ATickRunner::__COUNT==3);

namespace {
ATickRunner controller, timed, nested, oneShot, negative, normal, late;
ATickHandle negativeAlias;
std::unique_ptr<ATickRunner> constructed, victim;
std::vector<std::string> trace;
std::weak_ptr<int> operationLease;
void note(const char* n){
    trace.push_back(std::to_string(AGetMainObject()->GameClock())+":"+n);
}
void noCall(){assert(false&&"must not run");
}
}

void AScript(){
    assert(controller.IsStopped()&&controller.IsPaused());
    controller.GoOn(); // Cannot revive stopped handle.
    controller.Pause();
    controller.Stop();
    assert(controller.IsStopped()&&controller.IsPaused());

    for(int p:{-21,21}) {
        bool rejected=false;
        try {controller.Start(noCall,ATickRunner::ONLY_FIGHT,p);}catch(const std::invalid_argument&){rejected=true;}
        assert(rejected&&controller.IsStopped());
        rejected=false;
        try {AConnect([]{return true;},noCall,ATickRunner::ONLY_FIGHT,p);}catch(const std::invalid_argument&){rejected=true;}
        assert(rejected);
    }
    for(int mode:{ATickRunner::GLOBAL,ATickRunner::AFTER_INJECT,ATickRunner::__COUNT}) {
        bool rejected=false;
        try {controller.Start(noCall,mode,0);}catch(const std::invalid_argument&){rejected=true;}
        assert(rejected&&controller.IsStopped());
    }

    // Stopped ephemeral scopes must not fill the bounded queue or run a stale callback.
    for(int i=0;i<300;i++){ATickRunner temporary(noCall);assert(!temporary.IsStopped());}

    // Predicate connections and runners share the battle queue; tie order is
    // NEXT's deterministic registration order.
    AConnect([]{return true;},[]{note("cond0");});
    normal.Start([]{note("normal");});
    AConnect([]{return true;},[]{note("cond-3");},ATickRunner::ONLY_FIGHT,-3);
    negative.Start([]{note("negative");},ATickRunner::ONLY_FIGHT,-1);
    negativeAlias=negative;
    negativeAlias.Pause();assert(negative.IsPaused()&&!negative.IsStopped());
    negative.Start(noCall); // duplicate Start on a paused runner must not replace it
    assert(negative.IsPaused());
    negativeAlias.GoOn();assert(!negative.IsPaused());

    {
        auto lease=std::make_shared<int>(7);
        operationLease=lease;
        oneShot.Start([lease] {assert(*lease==7);note("one");oneShot.Stop();},
                      ATickRunner::ONLY_FIGHT,-2);
    }
    assert(!operationLease.expired());
    late.Start([]{note("late");},ATickRunner::ONLY_FIGHT,20);
    constructed=std::make_unique<ATickRunner>([]{note("ctor");},ATickRunner::ONLY_FIGHT,5);
    victim=std::make_unique<ATickRunner>(noCall,ATickRunner::ONLY_FIGHT,10);

    controller.Start([]{
        const int tick=AGetMainObject()->GameClock();
        note("control");
        if(tick==10){
            late.Pause();assert(late.IsPaused()&&!late.IsStopped());
            victim.reset(); // destruction during an earlier callback cancels later slot
            nested.Start([]{note("nested");},ATickRunner::ONLY_FIGHT,-5);
            assert(!nested.IsPaused());
        }else if(tick==11){
            assert(oneShot.IsStopped()&&oneShot.IsPaused()&&operationLease.expired());
            late.GoOn();assert(!late.IsPaused());
            oneShot.Start([]{note("again");oneShot.Stop();},ATickRunner::ONLY_FIGHT,-2);
        }else if(tick==12){
            late.Stop();late.GoOn();assert(late.IsStopped()&&late.IsPaused());
            nested.Pause();
        }else if(tick==13){
            nested.GoOn();
            negative.Stop();assert(negativeAlias.IsStopped()&&negativeAlias.IsPaused());
            timed.Stop();
        }
    },ATickRunner::ONLY_FIGHT,-20);

    // Register AFTER battle workers: must still execute BEFORE those workers.
    AConnect(ATime(1,0),[]{
        note("time");
        timed.Start([]{note("timed runner");},ATickRunner::ONLY_FIGHT,-10);
        assert(trace.back()=="10:time"); // Start never invokes synchronously
    });

    AConnect([]{return AGetMainObject()->GameClock()==14;},[]{
        const std::vector<std::string> expected={
          "10:time","10:control","10:timed runner","10:cond-3","10:one","10:negative","10:cond0","10:normal","10:ctor",
          "11:control","11:timed runner","11:nested","11:cond-3","11:negative","11:cond0","11:normal","11:ctor","11:late",
          "12:control","12:timed runner","12:cond-3","12:again","12:negative","12:cond0","12:normal","12:ctor",
          "13:control","13:nested","13:cond-3","13:cond0","13:normal","13:ctor",
          "14:control","14:nested","14:cond-3","14:cond0","14:normal","14:ctor",
        };
        assert(trace==expected);
        assert(oneShot.IsStopped()&&oneShot.IsPaused()&&negative.IsStopped());
        assert(late.IsStopped()&&timed.IsStopped()&&!nested.IsStopped());
        AvZNext::RequestStop();
    },ATickRunner::ONLY_FIGHT,20);

    // Neither constructor nor Start may execute before any real frame observation.
    assert(trace.empty());
}
