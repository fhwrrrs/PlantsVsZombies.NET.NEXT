// Native ordinary game test; no board writes or synthetic receipt.
#include <avz.h>
#include <cassert>
#include <cstdlib>
namespace {
ATickRunner owner;
int called=-1,id=-1;
bool stale=false;
long long fire=0;
}
void AScript(){
  aCobManager.SetList({{1,3}});
  const bool expectStale=std::getenv("QA_REPAIR_EXPECT_STALE")!=nullptr;
  owner.Start([expectStale]()->ACoroutine{
    auto* p=AGetPlantPtr(1,3,ACOB_CANNON);
    if(called>=0||!p||AGetCobRecoverTime(p)!=0)co_return;
    called=AGetMainObject()->GameClock();id=p->Id();
    owner.Stop();
    bool rejected=false;
    try{ACobManager::Plant(1,3);}catch(const std::logic_error&){rejected=true;}
    auto s=AvZNext::CobRepairFor(1,3);
    if(expectStale){assert(!rejected&&s&&s->phase=="queued"&&!s->Done());}
    else{assert(rejected&&!s);}
    std::cerr<<"REPAIRNATIVE stopped-scope tick="<<called<<" id="<<id<<" rejected="<<rejected<<'\n';
    co_return;
  });
  AConnect([=]{return called>=0&&AGetMainObject()->GameClock()>called&&fire==0&&!stale;},[=]{
    auto*p=AGetPlantPtr(1,3,ACOB_CANNON);assert(p&&p->Id()==id);
    try{ACobManager::Plant(1,3);}catch(const std::logic_error& e){
        stale=true;std::cerr<<"REPAIRNATIVE stale-retry "<<e.what()<<'\n';
    }
    if(expectStale){
        assert(stale&&!aCobManager.GetUsablePtr());
        std::cerr<<"REPAIRNATIVE BASELINE_QUEUED_RESERVATION\n";AvZNext::RequestStop();return;
    }
    assert(!stale);
    auto s=AvZNext::CobRepairFor(1,3);
    assert(s&&s->Succeeded()&&s->newIdentity==id&&s->requests.empty());
    assert(aCobManager.GetUsablePtr()==p);
    std::cerr<<"REPAIRNATIVE NORMAL_RETRY_COMPLETED sameID="<<id<<'\n';
    assert(aCobManager.Fire(2,7.7f)==0);fire=AvZNext::LastRequestId();
  });
  AConnect([]{return fire&&AvZNext::Ack(fire);},[]{
    auto* a=AvZNext::Ack(fire);assert(a&&a->result=="fired");
    assert(AGetPlantPtr(1,3,ACOB_CANNON)->Id()==id);
    std::cerr<<"REPAIRNATIVE NORMAL_FIRE_CONFIRMED "<<a->observedTick<<'\n';
    AvZNext::RequestStop();
  });
}
