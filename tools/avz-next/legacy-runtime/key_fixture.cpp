#include "legacy_runtime.h"
using namespace AvZ;
void AScript(){
    bool rejected=false;
    try{MouseRow();}catch(const std::logic_error&){rejected=true;}
    if(!rejected)throw std::runtime_error("mouse query outside frame accepted");
    KeyConnect('Q',[]{
        Card(SUNFLOWER,MouseRow(),MouseCol());
    });
    KeyConnect('W',[]{
        Card({{SUNFLOWER,MouseRow(),MouseCol()}});
        AvZNext::RequestStop();
    });
}
