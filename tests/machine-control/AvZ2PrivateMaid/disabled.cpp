#include <avz.h>
#include <cassert>
void AScript(){
    try{AMaidCheats::Dancing();assert(false);}catch(const std::logic_error&){}
    AConnect([]{return true;},[]{AvZNext::RequestStop();});
}
