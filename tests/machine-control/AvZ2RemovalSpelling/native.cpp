#include <avz.h>
#include <cassert>
void AScript(){
    AConnect([]{return true;},[start=-1,base=0LL]()mutable{
        const int t=AGetMainObject()->GameClock();if(start<0)start=t;
        if(t==start){
            assert(AGetPlantPtr(2,4,APEASHOOTER)&&AGetPlantPtr(2,4,APUMPKIN));
            assert(AGetPlantPtr(3,6,APEASHOOTER)&&AGetPlantPtr(3,6,ALILY_PAD));
            base=AvZNext::LastRequestId();
            bool rejected=false;try{ARemovePlant({{2,4},{2,4,APUMPKIN}});}catch(const std::invalid_argument&){rejected=true;}
            assert(rejected&&AvZNext::LastRequestId()==base);
            ARemovePlant({{2,4},{3,6}});
            assert(AvZNext::LastRequestId()==base+2);
            ARemovePlant(2,3,APUMPKIN); // requested type absent, documented priority fallback
            assert(AvZNext::LastRequestId()==base+3);
            ARemovePlant(1,1); // absent plant, no manufactured ACK
            assert(AvZNext::LastRequestId()==base+3);
        }else if(t==start+1){
            for(int i=1;i<=3;++i)assert(AvZNext::Ack(base+i)&&AvZNext::Ack(base+i)->result=="shoveled");
            assert(!AGetPlantPtr(2,4,APEASHOOTER)&&AGetPlantPtr(2,4,APUMPKIN));
            assert(!AGetPlantPtr(3,6,APEASHOOTER)&&AGetPlantPtr(3,6,ALILY_PAD));
            assert(!AGetPlantPtr(2,3));
            ARemovePlant({{2,4,{APUMPKIN}},{3,6,{ALILY_PAD}}});
            ARemovePlant(2,5,{APUMPKIN}); // cannot shovel outer pumpkin while occupied
            assert(AvZNext::LastRequestId()==base+6);
        }else if(t==start+2){
            assert(AvZNext::Ack(base+4)&&AvZNext::Ack(base+4)->result=="shoveled");
            assert(AvZNext::Ack(base+5)&&AvZNext::Ack(base+5)->result=="shoveled");
            assert(AvZNext::Ack(base+6)&&AvZNext::Ack(base+6)->result=="wrong-target-plant");
            assert(!AGetPlantPtr(2,4)&&!AGetPlantPtr(3,6));
            assert(AGetPlantPtr(2,5,APEASHOOTER)&&AGetPlantPtr(2,5,APUMPKIN));
            AvZNext::RequestStop();
        }
    });
}
