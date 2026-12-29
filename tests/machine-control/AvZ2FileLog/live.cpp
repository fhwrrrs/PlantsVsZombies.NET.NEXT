#include <avz.h>
#include <cassert>
ALogger<AFile> fileLogger("timer.txt");
void AScript(){
    fileLogger.Info("registration");
    std::tm stamp{};stamp.tm_year=126;stamp.tm_mon=11;stamp.tm_mday=27;fileLogger.Info("#",std::put_time(&stamp,"%Y/%m/%d"));
    ASetInternalLogger(fileLogger);
    ASelectCards({APUFF_SHROOM,ASUN_SHROOM,AFUME_SHROOM,ALILY_PAD,AWALL_NUT,APUMPKIN,AICE_SHROOM,AM_ICE_SHROOM,ASEA_SHROOM},1);
    AConnect([]{return true;},[id=0LL]()mutable{
        if(!id){
            fileLogger.Debug("native tick #",AGetMainObject()->GameClock());
            ACard(APUFF_SHROOM,1,4);id=AvZNext::LastRequestId();return;
        }
        if(auto r=AvZNext::Ack(id)){
            assert(r->result=="planted");
            AGetInternalLogger()->Info("actual receipt # at #",r->result,r->observedTick);
            AvZNext::RequestStop();
        }
    });
}
