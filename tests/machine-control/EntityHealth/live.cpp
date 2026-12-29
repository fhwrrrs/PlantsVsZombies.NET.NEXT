// The generated pinned header contains only reviewed read-only original source
// statements. No external plugin loader, arbitrary memory, process hooks or raw
// code from the rest of an original script is run.
#include "health_excerpt.h"
#include <iostream>
void AScript(){
    AConnect([]{return true;},[]{
        static long long request=0;
        static int tries=0;
        static bool planted=false,helm=false,shield=false,aggregated=false;
        if(request){
            if(auto ack=AvZNext::Ack(request)){
                if(ack->result=="planted"){planted=true;}
                else if(ack->result!="expired-observation")throw std::runtime_error(ack->result);
                request=0;
            }
        }
        if(!request&&!planted&&AIsSeedUsable(ASUNFLOWER)){
            auto* cob=AGetPlantPtr(1,3,ACOB_CANNON);
            if(cob&&OriginalFullCob(cob)){
                if(++tries>3)throw std::runtime_error("observation repeatedly expired");
                ACard(ASUNFLOWER,2,1);request=AvZNext::LastRequestId();
            }
        }
        bool complete=true,localHelm=false,localShield=false;
        for(auto& z:aAliveZombieFilter){
            if(!z.HasOneHp()||!z.HasTwoHp()){complete=false;continue;}
            localHelm|=z.OneHp()>0;localShield|=z.TwoHp()>0;
        }
        helm|=localHelm;shield|=localShield;
        if(complete&&(localHelm||localShield)){
            auto sums=OriginalH2OHealth();
            for(int n:sums)if(n<0)throw std::runtime_error("unexpected negative original HP aggregation");
            if(sums[3]>0||sums[4]>0||sums[5]>0)aggregated=true;
        }
        auto* flower=AGetPlantPtr(2,1,ASUNFLOWER);
        if(planted&&flower&&flower->HpMax()>=flower->Hp()&&helm&&shield&&aggregated&&AvZNext::Pending()==0){
            std::cerr<<"HPQA exact source read-only aggregate and full-cob predicate executed; legitimate Sunflower confirmed\n";
            AvZNext::RequestStop();
        }
    });
}
