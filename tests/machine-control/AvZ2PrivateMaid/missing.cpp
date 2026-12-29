#include <avz.h>
void AScript(){
    AMaidCheats::CallPartner();
    AConnect([]{return true;},[first=-1]()mutable{
        int tick=AGetMainObject()->GameClock();if(first<0)first=tick;
        if(tick-first==230)AMaidCheats::Stop();
        if(tick-first==255)AvZNext::RequestStop();
    });
}
