#include <avz.h>
#include <cassert>
AvZNext::PrivateHistoryRecorder recorder;
void AScript(){
    recorder.SetMaxSaveCnt(2000);
    recorder.StartRecord(10,0);
    AConnect([]{return true;},[first=-1]()mutable{
        const int t=AGetMainObject()->GameClock();if(first<0)first=t;
        if(t-first==19)ACard(ASUNFLOWER,1,1);
        if(t-first==600){
            assert(recorder.GetEndIdx()==61);
            assert(recorder.GetStartIdx()>=56&&recorder.GetStartIdx()<61);
            recorder.Stop();
            assert(AGetPlantPtr(1,1,ASUNFLOWER));
        }
        if(t-first==619)AvZNext::RequestStop();
    });
}
