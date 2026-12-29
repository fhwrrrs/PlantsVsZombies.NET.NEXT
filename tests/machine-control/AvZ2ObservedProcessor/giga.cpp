#include <avz.h>
#include <cassert>
void AScript(){
    AConnect([]{return true;},[]{
        if(AGetMainObject()->EnemiesHidden()){
            assert(!AvZNext::CurrentVisibleGigaHpByRow(1)&&!AvZNext::CurrentVisibleGigaPeakRow({1,2}));
        }else{
            assert(AvZNext::CurrentVisibleGigaHpByRow(1)==300);
            assert(AvZNext::CurrentVisibleGigaHpByRow(2)==50);
            assert(AvZNext::CurrentVisibleGigaHpByRow(3)==0);
            assert(AvZNext::CurrentVisibleGigaPeakRow({2,1})==1);
            assert(!AvZNext::CurrentVisibleGigaPeakRow({})&&!AvZNext::CurrentVisibleGigaPeakRow({0,1}));
        }
        AvZNext::RequestStop();
    });
}
