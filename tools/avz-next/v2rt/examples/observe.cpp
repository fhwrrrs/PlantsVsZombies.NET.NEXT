// A small ordinary reactive script. Compile this owned source with v2rt/entry.cpp,
// then use the real NEXT realtime runner. It neither predicts hidden enemies nor modifies game rules.
#include <avz.h>
void AScript(){
    static long long request=0;
    AConnect([]{return request==0&&AGetMainObject()->Sun()>=50&&AIsSeedUsable(ASUNFLOWER)&&AGetPlantIndex(3,1)<0;},
             []{ACard(ASUNFLOWER,3,1);request=AvZNext::LastRequestId();});
    AConnect([]{return request!=0;},[]{
        if(const auto* receipt=AvZNext::Ack(request)){
            if(receipt->result!="planted")throw std::runtime_error(receipt->result);
            AvZNext::RequestStop();
        }
    });
}
