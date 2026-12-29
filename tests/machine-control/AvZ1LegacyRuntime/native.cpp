#include "legacy_runtime.h"
#include <cassert>
using namespace AvZ;
void AScript(){
    SelectCards({ASUNFLOWER,APEASHOOTER,APUFF_SHROOM,AWALL_NUT,APUMPKIN,ALILY_PAD,ASQUASH,ACOFFEE_BEAN,AM_ICE_SHROOM});
    SetTime(-50,1);pao_operator.resetPaoList({{1,3},{5,3}});
    SetTime(0,1);Card(SUNFLOWER,1,1.1f);Card(APEASHOOTER,1,2.0f);
    Delay(2);Shovel(1,1);
    SetTime(5);pao_operator.pao(2,8.75);
    AConnect(ATime(1,9),[]{Card(SQUASH,2,8.0f);Card(PUFF_SHROOM,1,1.0f);});
    AConnect(ATime(1,12),[]{assert(!AGetPlantPtr(1,1,ASUNFLOWER)&&AGetPlantPtr(1,2,APEASHOOTER)&&!AGetPlantPtr(2,8,ASQUASH)&&AGetPlantPtr(1,1,APUFF_SHROOM));AvZNext::RequestStop();});
}
