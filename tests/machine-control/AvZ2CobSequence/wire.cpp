// Real SDK runtime, synthesized first-party board observations only.
#include <avz.h>
#include <cassert>
#include <limits>
namespace {
ACobManager rotation;
ACobManager priority(ACobManager::PRIORITY);
ACobManager spatial(ACobManager::SPACE);
std::vector<AGrid> abc={{1,3},{3,3},{5,3}};
template<class F> void invalid(F f){bool denied=false;try{f();}catch(const std::invalid_argument&){denied=true;}assert(denied);}
template<class F> void refused(F f){bool denied=false;try{f();}catch(const std::logic_error&){denied=true;}assert(denied);}
}
void AScript(){
    priority.SetList(abc);spatial.SetList(abc);
    AConnect(ATime(1,0),[]{
        assert(rotation.GetList()==abc); // native input unsorted
        rotation.SetNext(3);rotation.Skip(-4);
        assert(rotation.GetUsablePtr()->Id()==20);
        rotation.Skip(4);
        assert(rotation.GetUsablePtr()->Id()==30);
        rotation.Skip(std::numeric_limits<int>::min()); // signed modulo and no overflow
        assert(rotation.GetUsablePtr()->Id()==10);
        rotation.SetNext(1);
        auto p=AGetPlantPtr(1,3,ACOB_CANNON);
        assert(p&&AGetCobRecoverTime(p)==0);
        auto detached=*p;assert(AGetCobRecoverTime(&detached)==INT_MIN);
        invalid([&]{rotation.SetList({{1,3},{1,3}});});
        invalid([&]{rotation.SetList({{1,9}});});
        invalid([&]{rotation.SetNext(0);});
        assert(rotation.GetList()==abc&&rotation.GetUsablePtr()->Id()==10);
        priority.MoveToListTop(std::vector<AGrid>{{5,3},{3,3}});
        assert(priority.GetList()==std::vector<AGrid>({{5,3},{3,3},{1,3}}));
        invalid([&]{priority.MoveToListTop({{5,3},{5,3}});});
        invalid([&]{priority.MoveToListBottom(2,3);});
        priority.MoveToListBottom(5,3);
        assert(priority.GetList()==std::vector<AGrid>({{3,3},{1,3},{5,3}}));
        invalid([&]{priority.SetNext(1);});
        refused([&]{priority.Skip(1);});
        for(float col:{0.49f,9.51f,std::numeric_limits<float>::infinity(),std::numeric_limits<float>::quiet_NaN()})
            invalid([&]{rotation.Fire(2,col);});
        invalid([&]{rotation.Fire(7,8);});
        assert(AvZNext::Pending()==0);
        auto v=rotation.Fire({{1,.5f},{2,9.5f},{3,2.01f},{4,9}});
        assert(v==std::vector<int>({0,1,2,-1})); // not atomic, all individual outcomes reported
        assert(!priority.GetUsablePtr()&&spatial.Fire(2,8)==-1);
        refused([&]{ACobManager::RawFire(1,3,1,8);});
        assert(AvZNext::Pending()==3);
    });
    AConnect(ATime(1,1),[]{
        assert(AvZNext::Pending()==3); // no ACK yet despite ready snapshot
        assert(!rotation.GetUsablePtr()&&rotation.GetUsableList().empty());
        auto q=rotation.GetRecoverList();assert(q.size()==3);
        for(auto v:q)assert(v.ptr==nullptr&&v.recoverTime==-1);
    });
    AConnect(ATime(1,2),[]{
        assert(AvZNext::Pending()==0);
        assert(AvZNext::Ack(1)->result=="cursor-busy");
        assert(AvZNext::Ack(2)->result=="fired");
        assert(AvZNext::Ack(3)->result=="cancelled");
        // Identity 10 disappeared; ready 11 is newly observed at same grid.
        auto p=rotation.GetUsablePtr();assert(p&&p->Id()==11);
        // TIME had advanced on dispatch, not on ACK; no automatic retry of rejection.
        spatial.SetNext(5,3);assert(spatial.Fire(5,8)==-1);
        assert(spatial.RecoverFire(5,8)==-1); // source grid removed
        assert(rotation.GetList()==abc); // explicit refresh needed for auto materialization
        auto old=rotation.GetRecoverList();
        assert(old.front().ptr==nullptr&&old.front().recoverTime==INT_MIN);
        rotation.AutoSetList();
        assert(rotation.GetList()==std::vector<AGrid>({{1,3},{2,6},{3,3}}));
        priority.SetList(rotation.GetList());priority.MoveToListTop(2,6);
        assert(priority.GetUsablePtr()->Id()==40);
        assert(priority.Fire(1,8.87f)==0);
    });
    AConnect(ATime(1,3),[]{
        assert(AvZNext::Ack(4)->result=="fired");
        rotation.AutoGetList();assert(rotation.GetList().empty());
        assert(rotation.Fire(2,8)==-1&&rotation.RecoverFire(2,8)==-1);
        refused([&]{rotation.Skip(0);}); invalid([&]{rotation.SetNext(1);});
        assert(AvZNext::Pending()==0);AvZNext::RequestStop();
    });
}
