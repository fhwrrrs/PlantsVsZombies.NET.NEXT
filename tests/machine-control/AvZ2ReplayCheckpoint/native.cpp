#include <avz.h>
#include <cassert>
void AScript(){
    AConnect([]{return true;},[first=-1,id=0LL]()mutable{
        int now=AGetMainObject()->GameClock();
        if(first<0)first=now;
        if(now-first==19){ACard(ASUNFLOWER,1,1);id=AvZNext::LastRequestId();}
        if(now-first==39){
            auto* a=AvZNext::Ack(id);assert(a&&a->result=="planted"&&AGetPlantPtr(1,1,ASUNFLOWER));
            AvZNext::RequestStop();
        }
    });
}
