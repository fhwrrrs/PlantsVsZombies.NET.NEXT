#include <avz.h>
#include <cassert>
#ifndef QA_FOG
#define QA_FOG 0
#endif
void AScript(){
    AConnect([]{return true;},[old=-1,fire=false,ack=0LL,seen=std::set<int>{},hidden=0]()mutable{
        int t=AGetMainObject()->GameClock();
        if(QA_FOG){
            int known=0;hidden=0;
            for(const auto& p:aAlivePlantFilter)if(p.Type()==ACOB_CANNON){
                if(p.ObservedCobReady().has_value()){
                    assert(p.State()>=35&&p.State()<=38);++known;
                }else{
                    bool refused=false;try{(void)p.State();}catch(const std::logic_error&){refused=true;}assert(refused&&!p.ObservedCobState());++hidden;
                }
            }
            // Own plants may be listed, but no state for obscured cannon.
            assert(known==1&&hidden==1);
            if(t>=900){std::cerr<<"COBSTATEQA current fog: visible="<<known<<" hidden-state unavailable="<<hidden<<" tick="<<t<<'\n';AvZNext::RequestStop();}
            return;
        }
        auto* p=AGetPlantPtr(1,3,ACOB_CANNON);
        assert(p&&p->ObservedCobState());
        int phase=p->State();
        assert(phase>=35&&phase<=38);
        if(phase!=old){seen.insert(phase);std::cerr<<"COBSTATEQA engine phase "<<phase<<" tick="<<t<<'\n';old=phase;}
        assert(p->ObservedCobReady().has_value());
        if(*p->ObservedCobReady())assert(phase==37);
        const auto plants=AGetMainObject()->PlantArray();bool copied=false;for(int i=0;i<plants.Count();++i){auto q=plants[i];if(q.Id()==p->Id()){assert(q.State()==phase);copied=true;}}assert(copied);
        for(const auto& q:aAlivePlantFilter)if(q.Type()!=ACOB_CANNON){bool refused=false;try{(void)q.State();}catch(const std::logic_error&){refused=true;}assert(refused);}
        if(phase==37&&!fire){
            fire=true;
            ACobManager::RawFire(1,3,2,8.75f);ack=AvZNext::LastRequestId();
        }
        if(ack){if(auto r=AvZNext::Ack(ack)){assert(r->result=="fired");ack=0;}}
        if(fire&&!ack&&seen.size()==4&&phase==37&&t>1000){
            std::cerr<<"COBSTATEQA natural ready again "<<t<<'\n';AvZNext::RequestStop();
        }
    });
}
