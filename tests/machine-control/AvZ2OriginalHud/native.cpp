#include <avz.h>
#include <cassert>
#include <iostream>
void AScript(){
    aItemCollector.Stop();
    AConnect([]{return true;},[started=-1]()mutable{
        const int tick=AGetMainObject()->GameClock();
        auto map=AvZNext::ObservedOriginalHudMap();
        auto p=AGridToCoordinate(2,3.f);
        assert(p.first==240&&p.second==205);
        auto screen=AvZNext::OriginalLawnToHud(p.first,p.second);
        auto rect=AvZNext::OriginalLawnHudRect(p.first,p.second,20,15);
        assert(rect.x==screen.first&&rect.y==screen.second&&rect.width>0&&rect.height>0);
        if(started<0){
            started=tick;APainter painter;
            auto grid=[&]{painter.SetRectColor(AArgb(255,253,7,249));painter.Draw(rect,50);};
            auto literal=[&]{painter.SetRectColor(AArgb(255,3,252,19));painter.Draw(ARect(12,15,19,13),50);};
            if(std::getenv("QA_HUD_LITERAL_FIRST")){literal();grid();}else{grid();literal();}
            std::cerr<<"ORIGINALHUDQA "<<map.boardX<<' '<<map.boardY<<' '<<map.boardScale<<' '<<map.screenWidth<<' '<<map.screenHeight<<' '<<map.screenScale<<' '<<map.screenX<<' '<<map.screenY<<' '<<rect.x<<' '<<rect.y<<' '<<rect.width<<' '<<rect.height<<'\n';
        }
        if(tick-started>=55)AvZNext::RequestStop();
    });
}
