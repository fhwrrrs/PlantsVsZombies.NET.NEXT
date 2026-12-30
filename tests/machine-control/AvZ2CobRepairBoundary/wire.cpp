// Independent actual worker, first-party synthetic frame observations only.
#include <avz.h>
#include <cassert>
#include <cstdlib>
namespace {
ATickRunner owner;
std::string mode;
std::shared_ptr<const AvZNext::CobRepairStatus> status;
void start(){
    assert(aCobManager.Fire(2,8)==0);
    aCobManager.FixLatest();
    status=AvZNext::CobRepairFor(1,3);
    assert(status&&!status->Done());
}
}
void AScript(){
  mode=std::getenv("QA_REPAIR_MODE");
  aCobManager.SetList({{1,3}});
  if(mode=="stopped-before-launch"){
    owner.Start([]()->ACoroutine{
      owner.Stop(); // nested launch is refused by generic scheduler
      try{ACobManager::Plant(1,3);}catch(const std::logic_error&){}
      co_return;
    });
    AConnect(ATime(1,1),[]{
      auto s=AvZNext::CobRepairFor(1,3);
      bool overlap=false;
      try{ACobManager::Plant(1,3);}catch(const std::logic_error&){overlap=true;}
      if(overlap&&s&&s->phase=="queued"&&!s->Done())
          std::cerr<<"STOPPED_SCOPE_STALE_RESERVATION\n";
      if(overlap)throw std::logic_error("stopped scope left stale repair reservation");
      AvZNext::RequestStop();
    });
    return;
  }
  if(mode=="cancel"){
    owner.Start([]()->ACoroutine{owner.Pause();start();co_return;});
    AConnect(ATime(1,1),[]{owner.Stop();});
  }else AConnect(ATime(1,0),[]{start();});
  if(mode=="unknown-cooldown"){
    AConnect(ATime(1,206),[]{
      assert(status&&status->phase=="waiting-projectile"&&!status->Done()&&status->requests.empty());
      assert(AGetCobRecoverTime(AGetPlantPtr(1,3,ACOB_CANNON))==-1);
      std::cerr<<"UNKNOWN_COOLDOWN_NO_SHOVEL\n";
    });
  }
  AConnect([]{return status&&status->Done();},[]{
    assert(!status->Succeeded()&&status->requests.empty());
    if(mode=="shot-refused")assert(status->detail=="latest shot not verified fired");
    else if(mode=="cancel")assert(status->phase=="aborted");
    else assert(status->detail=="original cannon lost or replaced before safe shovel");
    auto* p=AGetPlantPtr(1,3,ACOB_CANNON);
    if(mode=="replaced"||mode=="unknown-cooldown")assert(p&&p->Id()==11&&aCobManager.GetUsablePtr()==p);
    if(mode=="lost")assert(!p);
    std::cerr<<"REPAIR_SAFE_STOP "<<status->phase<<' '<<status->detail<<'\n';
    AvZNext::RequestStop();
  });
}
