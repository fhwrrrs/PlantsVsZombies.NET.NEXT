#include <avz.h>
#include <cassert>
void AScript(){
    ASetGameSpeed(1.f);
    AConnect([]{return true;},[first=-1]() mutable {
        const int tick=AGetMainObject()->GameClock();
        if(first<0)first=tick;
        const int offset=tick-first;
        if(offset==100)ASetGameSpeed(2.f);
        if(offset==200)ASetGameSpeed(10.f);
        if(offset==300)ASetGameSpeed(.5f);
        if(offset==350)ASetGameSpeed(1.f);
        if(offset==400)AvZNext::RequestStop();
    });
}
