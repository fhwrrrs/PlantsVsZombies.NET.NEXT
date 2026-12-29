#include <avz.h>
#include <cassert>
void AScript(){
    ASetGameSpeed(1.5f);
    auto completed=std::make_shared<bool>(false);
    ASkipTick([]{return AGetMainObject()->GameClock()<40;},[completed]{
        assert(AGetMainObject()->GameClock()==40);*completed=true;
        std::cerr<<"SKIPPACEQA completion on actual native tick 40\n";
    });
    bool denied=false;try{ASkipTick([]{return false;});}catch(const std::logic_error&){denied=true;}assert(denied);
    AConnect([]{return true;},[completed]{
        int t=AGetMainObject()->GameClock();if(t<40)assert(!*completed);
        if(t>=60){assert(*completed);AvZNext::RequestStop();}
    });
}
