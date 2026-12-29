#include <avz.h>
#include <cassert>
void AScript(){
    AConnect([]{return AvZNext::Hidden();},[]{
        assert(AGetMainObject()->EnemiesHidden());
        bool unavailable=false;
        try{(void)AAliveFilter<AZombie>([](AZombie*){return true;}).Empty();}
        catch(const std::runtime_error&){unavailable=true;}
        assert(unavailable);
        AvZNext::RequestStop();
    });
}
