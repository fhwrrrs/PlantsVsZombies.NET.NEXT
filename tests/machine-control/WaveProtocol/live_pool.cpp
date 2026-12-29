// Test-owned C++ source, not a downloaded or user-attachment program.
// The isolated PoolSmoke fixture seeds two real cobs at R1C3 and R5C3.
// All ensuing input uses ordinary game rules.
#include <avz.h>
using namespace AvZ;
void Script(){
    SelectCards({SUNFLOWER,LILY_PAD,KERNEL_PULT,COB_CANNON,COFFEE_BEAN,ICE_SHROOM,M_ICE_SHROOM,BLOVER,PEASHOOTER});
    SetTime(-599,1);
    Card(SUNFLOWER,6,1);
    pao_operator.resetPaoList({{1,3},{5,3}});
    SetTime(-95,1);
    pao_operator.pao({{2,7.7},{4,8.8}});
    SetTime(10,1);
    Card(LILY_PAD,3,2);
}
