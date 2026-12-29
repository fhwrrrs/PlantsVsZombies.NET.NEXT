#include <avz.h>
#include <cassert>
void AScript(){AConnect([]{return true;},[]{
    assert(AvZNext::OriginalLawnCoordinatesActive()&&AvZNext::OriginalLawnOffset()==137);
    auto p=AvZNext::OriginalLawnToHud(240,205);assert(p.first==381&&p.second==164);
    auto q=AvZNext::OriginalLawnHudRect(240,205,20,15);assert(q.x==381&&q.y==164&&q.width==16&&q.height==12);
    auto r=AvZNext::OriginalLawnHudRect(240,205,20,15,APos::LEFT_TOP);assert(r.width==16&&r.height==12);
    APainter painter;painter.Draw(q,10);painter.Draw(ARect(12,15,19,13),10);AvZNext::RequestStop();
});}
