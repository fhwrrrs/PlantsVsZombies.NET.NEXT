#include <avz.h>
#include <cassert>
void AScript(){
    AConnect(ATime(1,0),[]{
        ACard(APEASHOOTER,{{3,4},{1,5}});
        ACard(1,std::vector<APosition>{{2,9},{1,6}});
        ACard(std::vector<APlantType>{ALILY_PAD,ASQUASH},std::vector<AGrid>{{3,4},{4,4}});
        ACard(std::vector<ACardName>{{APUMPKIN,3,4}});
        AvZNext::RequestStop();
    });
}
