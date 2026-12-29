#include <avz.h>
#include <cassert>
void AScript(){
    AConnect([]{return true;},[tickStart=-1,firstMain=0LL,firstPool=0LL,firstWall=0LL,
             replaceWall=0LL,staleWall=0LL,secondPumpkin=0LL,secondPool=0LL,thirdMain=0LL,thirdPumpkin=0LL,oldWall=-1]()mutable{
        int tick=AGetMainObject()->GameClock();if(tickStart<0)tickStart=tick;
        switch(tick-tickStart){
        case 0:
            assert(AGetPlantPtr(2,4,APEASHOOTER)&&AGetPlantPtr(2,4,APUMPKIN));
            assert(AGetPlantPtr(3,6,APEASHOOTER)&&AGetPlantPtr(3,6,ALILY_PAD));
            oldWall=AGetPlantPtr(2,4,APEASHOOTER)->Id();
            firstMain=AvZNext::PriorityShovel(2,4).value();
            firstPool=AvZNext::PriorityShovel(3,6).value();
            firstWall=AvZNext::PriorityShovel(2,3).value();
            ACard(APEASHOOTER,2,4);replaceWall=AvZNext::LastRequestId();
            staleWall=AvZNext::PriorityShovel(2,4).value();
            thirdMain=AvZNext::PriorityShovel(2,5).value();
            assert(!AvZNext::PriorityShovel(1,1));
            break;
        case 1:
            for(auto id:{firstMain,firstPool,firstWall,thirdMain})assert(AvZNext::Ack(id)&&AvZNext::Ack(id)->result=="shoveled");
            assert(AvZNext::Ack(replaceWall)&&AvZNext::Ack(replaceWall)->result=="planted");
            assert(AvZNext::Ack(staleWall)&&AvZNext::Ack(staleWall)->result=="plant-replaced");
            assert(AGetPlantPtr(2,4,APEASHOOTER)&&AGetPlantPtr(2,4,APUMPKIN));
            assert(!AGetPlantPtr(3,6,APEASHOOTER)&&AGetPlantPtr(3,6,ALILY_PAD));
            assert(!AGetPlantPtr(2,3,AWALL_NUT)&&AGetPlantPtr(2,4,APEASHOOTER)->Id()!=oldWall);
            secondPumpkin=AvZNext::PriorityShovel(2,4,{APUMPKIN}).value();
            secondPool=AvZNext::PriorityShovel(3,6).value();
            assert(!AGetPlantPtr(2,5,APEASHOOTER)&&AGetPlantPtr(2,5,APUMPKIN));
            thirdPumpkin=AvZNext::PriorityShovel(2,5).value();
            break;
        case 2:
            assert(AvZNext::Ack(secondPumpkin)&&AvZNext::Ack(secondPumpkin)->result=="wrong-target-plant");
            for(auto id:{secondPool,thirdPumpkin})assert(AvZNext::Ack(id)&&AvZNext::Ack(id)->result=="shoveled");
            assert(AGetPlantPtr(2,4,APEASHOOTER)&&AGetPlantPtr(2,4,APUMPKIN)&&!AGetPlantPtr(3,6)&&!AGetPlantPtr(2,5)&&!AGetPlantPtr(2,3,AWALL_NUT));
            AvZNext::RequestStop();
            break;
        }
    });
}
