#include <avz.h>
#include <cassert>
void AScript(){
    AConnect([]{return true;},[]{
        try{(void)AGetMainObject()->RefreshCountdown();assert(false);}catch(const std::logic_error&){}
        try{(void)AGetMainObject()->ZombieList();assert(false);}catch(const std::logic_error&){}
        AvZNext::RequestStop();
    });
}
