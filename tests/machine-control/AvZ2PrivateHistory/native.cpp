#include <avz.h>
#include <cassert>
AvZNext::PrivateHistoryRecorder recorder;
void AScript(){
    recorder.SetMaxSaveCnt(4);
    recorder.StartRecord(5,8);
    AConnect([]{return true;},[first=-1]()mutable{
        const int tick=AGetMainObject()->GameClock();
        if(first<0)first=tick;
        if(tick-first==19)ACard(ASUNFLOWER,1,1);
        if(tick-first==75){
            assert(recorder.GetEndIdx()==24);
            assert(recorder.GetStartIdx()==20);
            recorder.Stop();
            assert(!recorder.IsRecording());
        }
        if(tick-first==89){
            assert(recorder.GetEndIdx()==24&&recorder.GetStartIdx()==20);
            assert(AGetPlantPtr(1,1,ASUNFLOWER));
            AvZNext::RequestStop();
        }
    });
}
