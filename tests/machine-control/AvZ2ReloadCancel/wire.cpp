#include "avz.h"
void AScript(){
    ASetReloadMode(AReloadMode::MAIN_UI);
    ASetReloadCancelKey('C');
    AConnect(ATime(1,-1),[]{ACard(ASUNFLOWER,3,2);});
    AConnect(ATime(1,0),[]{ACard(ASUNFLOWER,3,3);});
    AConnect('Q',[]{ACard(ASUNFLOWER,4,2);});
}
