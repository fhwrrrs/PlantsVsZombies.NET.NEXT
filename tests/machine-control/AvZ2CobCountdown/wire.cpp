#include <avz.h>
#include <cassert>
void AScript(){
    AConnect([]{return true;},[]{
        auto* p=AGetPlantPtr(1,3,ACOB_CANNON);assert(p);
        if(auto count=p->ObservedCobStateCountdown()){assert(p->State()==35&&p->StateCountdown()==*count&&*count>=0&&*count<=3000);}
        else{bool denied=false;try{(void)p->StateCountdown();}catch(const std::logic_error&){denied=true;}assert(denied);}
        AvZNext::RequestStop();
    });
}
