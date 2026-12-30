#include <avz.h>
#include <cassert>
#include <cstdio>
void AScript(){
    AvZNext::DeclarePrivateScopedMods(2);
    ASelectCards({ASUNFLOWER,ALILY_PAD,AWALL_NUT,APUMPKIN,AICE_SHROOM,ADOOM_SHROOM,ACOFFEE_BEAN,AGARLIC,APEASHOOTER},1);
    AConnect([]{return true;},[start=-1,registered=false]()mutable{
        auto& r=AvZNext::Detail::r();const int t=r.current->tick;const AGrid cell{1,9};
        auto squash=[&]{return std::any_of(r.current->originalFullPlants.begin(),r.current->originalFullPlants.end(),[&](const APlant& p){return p.Row()==0&&p.Col()==8&&p.Type()==ASQUASH;});};
        if(start<0){
            if(t%50==0)std::fprintf(stderr,"OVERLAP_WAIT tick=%d squash=%d ready=%d nativeReject=%d\n",t,static_cast<int>(squash()),static_cast<int>(AIsSeedUsable(AICE_SHROOM)),AAsm::GetPlantRejectType(AICE_SHROOM,0,8));
            if(t>500)throw std::runtime_error("native Squash overlap setup did not yield legal target");
            if(!squash()||!AIsSeedUsable(AICE_SHROOM)||AAsm::GetPlantRejectType(AICE_SHROOM,0,8)!=AAsm::NIL)return;
            assert(AGetPlantIndex(1,9,AICE_SHROOM)==-2);
            start=t;ACard(AICE_SHROOM,1,9);ACard(AICE_SHROOM,1,9);return;
        }
        if(t==start+1){
            assert(squash()&&AGetPlantIndex(1,9,AICE_SHROOM)==-2);
            const auto* first=AvZNext::Ack(1);const auto* second=AvZNext::Ack(2);
            assert(first&&second&&first->result=="planted"&&first->observedTick==start);
            assert(second->result=="seed-not-ready"&&second->observedTick==start);
            assert(AvZNext::OriginalObservedAshPlacementReady(AICE_SHROOM,cell));
            AvZNext::CorrectOriginalObservedAshEffect(AICE_SHROOM,cell,100);
            registered=true;std::fprintf(stderr,"NATIVE_OVERLAP_CONFIRMED %d\n",t);
        }
        if(t>=start+106&&r.effectVerifications.empty()){
            assert(registered);
            std::fputs("NATIVE_OVERLAP_OK\n",stderr);AvZNext::RequestStop();
        }
    });
}
