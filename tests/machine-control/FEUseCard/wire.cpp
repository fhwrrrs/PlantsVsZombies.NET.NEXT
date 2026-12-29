#include <avz_fe_grid.h>
#include "fe-reviewed.h"
void AScript(){
    AConnect([]{return true;}, []{
        const int tick=AGetMainObject()->GameClock();
        if(tick==100)UseCard(ASUNFLOWER,1,1);
        if(tick==103)AvZNext::RequestStop();
    });
}
