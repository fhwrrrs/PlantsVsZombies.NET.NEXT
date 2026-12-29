// Original test-owned two-cannon sequence. It uses the same supported AvZ1
// list/pao/recoverPao calls as classic12, NOT its twelve-cannon formation.
// Supplementary defensive plants are ordinary reactive test-driver actions, separately logged.
#include <avz.h>
using namespace AvZ;
void Script(){
    SelectCards({SUNFLOWER,LILY_PAD,PEASHOOTER,KERNEL_PULT,COB_CANNON,COFFEE_BEAN,ICE_SHROOM,M_ICE_SHROOM,BLOVER});
    SetTime(-599,1);
    pao_operator.resetPaoList({{1,3},{5,3}});
    SetTime(-95,1);
    pao_operator.pao({{2,9.0},{5,9.0}});
    // Recovery waits for the game's ordinary cannon state, not a new cooldown.
    // Only one cooling cannon can be waiting in the adapter at once.
    // Space the requests using the first wave's already observed anchor.
    SetTime(-95,2);pao_operator.recoverPao(2,7.7);
    SetTime(3800,1);pao_operator.recoverPao(5,8.8);
    SetTime(6000,1);pao_operator.recoverPao(2,8.8);
    SetTime(7800,1);pao_operator.recoverPao(5,7.7);
}
