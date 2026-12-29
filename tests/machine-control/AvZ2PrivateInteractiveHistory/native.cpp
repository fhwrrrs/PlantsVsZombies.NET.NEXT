#include <avz.h>
#include <cassert>
AvZNext::PrivateHistoryRecorder history;
void AScript(){
    history.SetMaxSaveCnt(6);history.StartRecord(5,4);
    AConnect([]{return true;},[first=-1,plant=0LL]()mutable{
        int t=AGetMainObject()->GameClock();if(first<0)first=t;
        if(t-first==19){ACard(ASUNFLOWER,1,1);plant=AvZNext::LastRequestId();}
        if(t-first==35){
            assert(AvZNext::Ack(plant)&&AvZNext::Ack(plant)->result=="planted");assert(AGetPlantPtr(1,1,ASUNFLOWER));
            history.Stop();assert(history.GetStartIdx()==6&&history.GetEndIdx()==12);
            assert(!history.ShowOneTick(4));
            assert(history.StartPlayback(6)&&history.GetPlayIdx()==6&&history.IsPlaying());
            assert(history.PlayNext()&&history.GetPlayIdx()==7);
            history.PausePlayback();assert(history.IsPlaybackPaused()&&!history.PlayNext()&&history.GetPlayIdx()==7);
            history.ResumePlayback();assert(!history.IsPlaybackPaused());
            assert(history.PlayNext()&&history.GetPlayIdx()==8);
            assert(history.ShowOneTick(11));
            history.StopPlayback();assert(!history.IsPlaying());
            assert(history.ShowOneTick(6)); // independent seek back, no live rewind
            assert(AGetMainObject()->GameClock()==t&&AGetPlantPtr(1,1,ASUNFLOWER));
        }
        if(t-first==40){assert(AGetPlantPtr(1,1,ASUNFLOWER));AvZNext::RequestStop();}
    });
}
