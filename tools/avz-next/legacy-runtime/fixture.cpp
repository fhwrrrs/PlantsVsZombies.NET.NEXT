#include "legacy_runtime.h"
using namespace AvZ;
void AScript(){
    bool rejected=false;
    try{Delay(1);}catch(const std::logic_error&){rejected=true;}
    if(!rejected)throw std::runtime_error("Delay without cursor accepted");
    SetTime(-1,1);
    Card(SUNFLOWER,3,2);
    Delay(1);
    Card(SUNFLOWER,3,3);
    SetTime(2);
    Shovel(3,1);
    SetTime(2);
    Card({{SUNFLOWER,4,.8f}});
    AConnect(ATime(1,3),[]{
        Card(SUNFLOWER,4,1.6f); // immediate live dispatch, independent of stale registration cursor
        bool rejected=false;
        try{Delay(1);}catch(const std::logic_error&){rejected=true;}
        if(!rejected)throw std::runtime_error("live cursor mutation did not fail");
        AvZNext::RequestStop();
    });
}
