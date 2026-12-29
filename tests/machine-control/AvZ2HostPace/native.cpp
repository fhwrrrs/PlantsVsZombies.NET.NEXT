#include <avz.h>
#include <cassert>
#include <iostream>
void AScript(){
    ASetGameSpeed(.1f);
    AConnect([]{return true;},[first=-1,switched=false]()mutable{
        int now=AGetMainObject()->GameClock();
        if(first<0)first=now;
        if(now-first==20){assert(!switched);ASetGameSpeed(2.0f);switched=true;std::cerr<<"PACEQA native switch "<<now<<"\n";}
        if(now-first==40){assert(switched);std::cerr<<"PACEQA native finish "<<now<<"\n";AvZNext::RequestStop();}
    });
}
