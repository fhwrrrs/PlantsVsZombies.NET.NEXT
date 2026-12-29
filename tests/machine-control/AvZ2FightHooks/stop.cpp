#include <avz.h>
#include <cassert>
AOnEnterFight(std::cerr<<"ENTER ONLY\n");
AOnExitFight(assert(false&&"local stop is not actual fight exit"));
void AScript(){
    AConnect([]{return true;},[]{AvZNext::RequestStop();});
}
