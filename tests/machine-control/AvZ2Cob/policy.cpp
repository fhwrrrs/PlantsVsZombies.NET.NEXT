#include "avz.h"
#include <cassert>
void AScript(){
  aCobManager.SetList({{1,3},{5,3}});
  AConnect([]{return AGetMainObject()->GameClock()==20;},[]{
    assert(aCobManager.GetUsablePtr());
    auto a=aCobManager.Fire({{2,7.70f},{5,8.80f}});
    assert(a==std::vector<int>({0,1}));
    assert(aCobManager.Fire(2,9)==-1);
  });
  AConnect([]{return AGetMainObject()->GameClock()==22;},[]{
    auto q=aCobManager.GetRecoverList();
    assert(q.size()==2 && q[0].recoverTime==-1 && q[1].recoverTime==-1);
    assert(aCobManager.RecoverFire(2,9)==-1);
    aCobManager.SetSequentialMode(ACobManager::SPACE);
    aCobManager.SetNext(2);
    assert(aCobManager.RecoverFire(4,8.8f)==1);
  });
  AConnect([]{return AGetMainObject()->GameClock()==24;},[]{
    aCobManager.SetSequentialMode(ACobManager::PRIORITY);
    aCobManager.MoveToListTop(5,3);
    assert(aCobManager.GetList().front()==(AGrid{5,3}));
    assert(aCobManager.Fire(2,7.7f)==1);
  });
  AConnect([]{return AGetMainObject()->GameClock()==26;},[]{assert(AvZNext::Pending()==0);AvZNext::RequestStop();});
}
