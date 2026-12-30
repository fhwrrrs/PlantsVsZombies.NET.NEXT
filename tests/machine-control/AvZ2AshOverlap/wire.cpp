#include <avz.h>
#include <cassert>
#include <cstdio>
#include <string_view>
void AScript(){
    const char* raw=std::getenv("QA_ASH_OVERLAP");
    std::string_view mode=raw?raw:"good";
    bool called=false;
    AConnect([]{return true;},[mode,called]() mutable {
        auto& r=AvZNext::Detail::r();const int t=r.current->tick;
        const auto type=mode=="doom"?ADOOM_SHROOM:AICE_SHROOM;
        const AGrid cell{1,9};
        if(t==16224&&mode=="cross-tick")ACard(type,cell.row,cell.col);
        if(t==16225){
            ACard(type,cell.row,cell.col);
            if(mode=="ambiguous-request"||mode=="retry"||mode=="ordinary-retry"||
               mode=="retry-reverse"||mode=="retry-wrong-tick"||mode=="retry-unknown"||
               mode=="retry-missing"||mode=="retry-both-refused")ACard(type,cell.row,cell.col);
            return;
        }
        if(t==16226){
            const int old=AGetPlantIndex(1,9,type);
            if(mode=="ordinary"||mode=="ordinary-retry")assert(old>=0);else assert(old==-2);
            bool ready=AvZNext::OriginalObservedAshPlacementReady(type,cell);
            if(mode=="good"||mode=="doom"||mode=="ordinary"||mode=="retry"||mode=="ordinary-retry"||mode=="retry-reverse"){
                assert(ready);AvZNext::CorrectOriginalObservedAshEffect(type,cell,100);
                assert(AvZNext::OriginalObservedAshPlacementReady(type,cell));
                AvZNext::CorrectOriginalObservedAshEffect(type,cell,100); // same-frame idempotence only
                called=true;
            }else if(mode=="legacy")assert(ready); // subsequent frame uses old lookup, precisely former wait
            else if(mode!="stale"){
                assert(!ready);std::fputs("OVERLAP_NEGATIVE_OK\n",stderr);AvZNext::RequestStop();return;
            }
        }
        if(mode=="legacy" && t==16308){assert(AGetPlantIndex(1,9,type)>=0);AvZNext::CorrectOriginalObservedAshEffect(type,cell,100);}
        if(mode=="stale" && t==16229){assert(AGetPlantIndex(1,9,type)==-2);assert(!AvZNext::OriginalObservedAshPlacementReady(type,cell));std::fputs("OVERLAP_NEGATIVE_OK\n",stderr);AvZNext::RequestStop();}
        if(t>=16327 && called && r.effectVerifications.empty()){std::fputs("OVERLAP_CORRECT_OK\n",stderr);AvZNext::RequestStop();}
    });
}
