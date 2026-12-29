#include <avz.h>
#include <cassert>
void AScript(){
    aItemCollector.Stop();
    aPainter.SetRectColor(AArgb(255,255,0,255));
    aPainter.SetTextColor(AArgb(255,0,255,17));
    AConnect([]{return true;},[]{
        static int first=-1;
        int now=AGetMainObject()->GameClock();
        if(first<0){
            assert(AArgb(255,255,0,255)==0xffff00ffu);
            aPainter.Draw(ARect(220,120,80,40),180);
            aPainter.Draw(AText("QA HUD",220,180,APos::RIGHT_BUTTOM,false),180);
            // Non-ASCII transport is UTF-8, actual glyph support depends on font.
            aPainter.SetTextColor(AArgb(255,17,0,255));
            aPainter.Draw(AText("状态",220,220,APos::RIGHT_BUTTOM,false),180);
            first=now;
        }
        if(now>=first+220)AvZNext::RequestStop();
    });
}
