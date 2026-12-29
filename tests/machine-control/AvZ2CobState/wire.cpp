#include <avz.h>
#include <cassert>
void AScript(){
    AConnect([]{return true;},[]{
        const auto* p=AGetPlantPtr(1,3,ACOB_CANNON);
        assert(p);
        if(p->ObservedCobState()){assert(p->State()>=35&&p->State()<=38);}
        else{bool denied=false;try{(void)p->State();}catch(const std::logic_error&){denied=true;}assert(denied);}
        AvZNext::RequestStop();
    });
}
