#include <avz.h>
void AScript(){
    AMaidCheats::Dancing();
    AConnect([]{return true;},[first=-1]()mutable{
        int tick=AGetMainObject()->GameClock();if(first<0)first=tick;
        if(tick-first==40)AvZNext::RequestStop(); // deliberate no explicit maid Stop
    });
}
