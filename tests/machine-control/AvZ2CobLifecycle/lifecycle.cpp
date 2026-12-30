#include <avz.h>
#include <cassert>
#include <cstdlib>
#include <string_view>
namespace {
long long first=0,second=0,rejectCold=0;
bool guard=false;
std::string_view mode(){
    const char* p=std::getenv("PVZ_QA_COB_LIFECYCLE");
    return p?p:"cross-wave";
}
void checkReady(){
    auto*a=AGetPlantPtr(1,3,ACOB_CANNON),*b=AGetPlantPtr(5,3,ACOB_CANNON);
    if(!a||!b||AGetCobRecoverTime(a)!=0||AGetCobRecoverTime(b)!=0)return;
    if(mode()=="cross-wave"){
        if(ANowWave()!=0)return;
        first=AvZNext::ScheduleRawFire({1,20},1,3,2,7.70f);
        second=AvZNext::ScheduleRawFire({2,-95},5,3,4,8.80f);
        bool declined=false;
        try{AvZNext::ScheduleRawFire({2,20},1,3,2,8.f);}
        catch(const std::logic_error&){declined=true;}
        assert(declined&&AvZNext::LastRequestId()==second&&AvZNext::Pending()==2);
        std::cerr<<"LIFECYCLE guards: independent queued waves; same-source reservation refused\n";
    }else{
        const int wave=ANowWave();
        const int relative=ANowTime(wave);
        if(wave!=1||relative<10||relative>200)return;
        const int target=relative+(mode()=="parent-disconnect"?150:75);
        first=AvZNext::ScheduleRawFire({wave,target},1,3,2,7.70f);
        std::cerr<<"LIFECYCLE future request="<<first<<" wave="<<wave<<" relative="<<target<<" dispatchTick="<<AGetMainObject()->GameClock()<<'\n';
    }
}
}
void AScript(){
    AConnect([] {return true;},[]{
        if(!first){checkReady();return;}
        if(mode()=="worker-error"||mode()=="parent-disconnect")throw std::runtime_error("FIRSTPARTY_QA controlled worker interruption after native acceptance");
        if(mode()=="epoch-pause")return;
        assert(mode()=="cross-wave");
        auto a=AvZNext::Ack(first);
        if(a&&!guard){
            assert(a->result=="fired");
            bool past=false;
            try{AvZNext::ScheduleRawFire({1,20},1,3,2,7.70f);}
            catch(const std::invalid_argument&){past=true;}
            assert(past&&AvZNext::LastRequestId()==second);
            rejectCold=AvZNext::ScheduleRawFire({1,ANowTime(1)+5},1,3,2,7.70f);
            guard=true;
        }
        const auto* cold=AvZNext::Ack(rejectCold),*b=AvZNext::Ack(second);
        if(cold&&b){
            assert(cold->result=="cob-not-ready");
            assert(b->result=="fired");
            assert(a&&a->observedTick<cold->observedTick&&cold->observedTick<b->observedTick);
            if(AGetMainObject()->GameClock()>b->observedTick+420){
                assert(AvZNext::Pending()==0);
                std::cerr<<"LIFECYCLE actual two waves, cooling rejection and prior-time guard complete\n";
                AvZNext::RequestStop();
            }
        }
    });
    // Finite ordinary defense of a potentially exposed source cell between waves.
    if(mode()=="cross-wave") AConnect(ATime(1,200),[]{ACard(AWALL_NUT,1,7);});
}
