#include <dsl/shorthand.h>
#include <cassert>
void AScript(){
    aItemCollector.Stop();
    AConnect(ATime(1,0),At(-100_cs) Card(ASUNFLOWER,1,1));
    ATimeline shell=At(20_cs) Shovel(2,4,APUMPKIN);
    ATimeline nut=At(20_cs) Card(AWALL_NUT,2,2);
    OnWave(1_1 % 2,2_2 % 1) nut | shell;
    At(1_wave + 30_cs) Do {
        At(now + 2_cs) Card(APEASHOOTER,2,1);
    };
    At(1_wave + 40_cs) CoDo {
        co_await 2;
        assert(AGetPlantPtr(2,1,APEASHOOTER));
        At(now) Shovel(2,1);
    };
    // At the end of wave 2's action window, verify native effects.
    At(2_wave + 30_cs) Do {
        assert(AGetPlantPtr(1,1,ASUNFLOWER));
        assert(AGetPlantPtr(2,4,APEASHOOTER)&&!AGetPlantPtr(2,4,APUMPKIN));
        assert(!AGetPlantPtr(2,1,APEASHOOTER));
        assert(AGetPlantPtr(2,2,AWALL_NUT));
        AvZNext::RequestStop();
    };
}
