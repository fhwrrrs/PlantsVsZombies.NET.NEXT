#include "avz.h"
#include <cassert>
#ifndef QA_PLANT
#define QA_PLANT 0
#endif
#ifndef QA_COLLISION
#define QA_COLLISION 0
#endif
#ifndef QA_REJECT
#define QA_REJECT 0
#endif
void AScript(){
    static bool launched=false;
    static long long f1=0,f2=0;
    static int initialId=-1,callTick=-1;
    static std::shared_ptr<const AvZNext::CobRepairStatus> status;
    static std::shared_ptr<const AvZNext::CobRepairStatus> plantReject;
    if constexpr(QA_REJECT)aCobManager.SetList({{5,6}});
    else if constexpr(QA_PLANT==0)aCobManager.SetList({{1,1}});
    AConnect([]{return !launched&&AGetMainObject()->GameClock()>700;},[]{
        assert(AGetMainObject()->Scene()==4);
        if constexpr(QA_COLLISION){
            auto* a=AGetPlantPtr(1,1,ACOB_CANNON);
            if(!a||AGetCobRecoverTime(a)!=0)return;
            for(auto& z:aAliveZombieFilter){
                // Current visible position only; choose a nearby nominal
                // crosshair, not future spawn or private hit predictions.
                float x=z.Abscissa();
                if(x<520||x>680||z.Row()==0)continue;
                float col=std::clamp((x-145.f)/80.f,.5f,9.5f);
                callTick=AGetMainObject()->GameClock();
                assert(aCobManager.RoofFire(z.Row()+1,col)==0);f1=AvZNext::LastRequestId();
                std::cerr<<"ROOFQA collision aim tick="<<callTick<<" row="<<z.Row()+1<<" x="<<x<<" col="<<col<<'\n';
                launched=true;return;
            }
            return;
        }else if constexpr(QA_REJECT){
            auto* p=AGetPlantPtr(5,6,ACOB_CANNON);
            if(!p||AGetCobRecoverTime(p)!=0)return;
            initialId=p->Id();callTick=AGetMainObject()->GameClock();
            assert(aCobManager.RoofFire(4,8.8f)==0);f1=AvZNext::LastRequestId();
            aCobManager.FixLatest();status=AvZNext::CobRepairFor(5,6);
            ACobManager::Plant(3,3);plantReject=AvZNext::CobRepairFor(3,3);
            assert(status&&plantReject);
        }else if constexpr(QA_PLANT){
            ACobManager::Plant(3,3);
            status=AvZNext::CobRepairFor(3,3);
            assert(status);
        }else{
            auto* a=AGetPlantPtr(1,1,ACOB_CANNON);
            auto* b=AGetPlantPtr(5,6,ACOB_CANNON);
            if(!a||!b||AGetCobRecoverTime(a)!=0||AGetCobRecoverTime(b)!=0)return;
            initialId=a->Id();callTick=AGetMainObject()->GameClock();
            assert(ACobManager::GetRoofFlyTime(1,9)==375&&ACobManager::GetRoofFlyTime(6,8.8f)==375);
            assert(aCobManager.GetRoofUsablePtr(9)==a);
            assert(aCobManager.RoofFire(2,9)==0);f1=AvZNext::LastRequestId();
            ACobManager::RawRoofFire(5,6,4,8.8f);f2=AvZNext::LastRequestId();
            aCobManager.FixLatest();
            status=AvZNext::CobRepairFor(1,1);assert(status);
            std::cerr<<"ROOFQA call="<<callTick<<" oldCannon="<<initialId<<'\n';
        }
        launched=true;
    });
    if constexpr(QA_COLLISION)AConnect([]{return launched&&AvZNext::Ack(f1)&&AGetMainObject()->GameClock()>callTick+400&&AvZNext::Pending()==0;},[]{
        auto* a=AvZNext::Ack(f1);assert(a&&a->result=="fired"&&a->observedTick==callTick+12);
        AvZNext::RequestStop();
    });
    AConnect([]{return launched&&status&&status->Done();},[]{
        if constexpr(QA_REJECT){
            if(!plantReject||!plantReject->Done()||AvZNext::Pending())return;
            assert(!status->Succeeded()&&!plantReject->Succeeded());
            assert(status->detail.find("budget insufficient")!=std::string::npos);
            assert(plantReject->detail.find("budget insufficient")!=std::string::npos);
            assert(status->requests.empty()&&plantReject->requests.empty());
            auto* p=AGetPlantPtr(5,6,ACOB_CANNON);assert(p&&p->Id()==initialId);
            auto* ack=AvZNext::Ack(f1);assert(ack&&ack->result=="fired");
            std::cerr<<"ROOFQA rejected without mutation "<<status->detail<<" / "<<plantReject->detail<<'\n';
            AvZNext::RequestStop();return;
        }
        if(!status->Succeeded()){
            std::cerr<<"ROOFQA repair failed phase="<<status->phase<<" detail="<<status->detail<<" requests="<<status->requests.size()<<'\n';
            throw std::runtime_error("ordinary roof repair failed");
        }
        auto* cob=AGetPlantPtr(QA_PLANT?3:1,QA_PLANT?3:1,ACOB_CANNON);
        assert(cob&&cob->Id()==status->newIdentity&&cob->Id()!=initialId);
        if(AGetCobRecoverTime(cob)!=0)return;
        if(AvZNext::Pending())return;
        if constexpr(!QA_PLANT){
            auto* a=AvZNext::Ack(f1);auto* b=AvZNext::Ack(f2);
            assert(a&&b&&a->result=="fired"&&b->result=="fired");
            assert(a->observedTick==callTick+12&&b->observedTick==callTick+12);
        }
        std::cerr<<"ROOFQA repair complete newCannon="<<status->newIdentity<<" completedTick="<<status->finishedTick
            <<" readyTick="<<AGetMainObject()->GameClock()<<" requests="<<status->requests.size()<<'\n';
        AvZNext::RequestStop();
    });
}
