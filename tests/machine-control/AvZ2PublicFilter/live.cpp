#include <avz.h>
#include <cassert>
#include <ranges>
#ifndef QA_FOG
#define QA_FOG 0
#endif
void AScript(){
    ASelectCards({APEASHOOTER,ASUNFLOWER,APUFF_SHROOM,ALILY_PAD,AWALL_NUT,APUMPKIN,AICE_SHROOM,AM_ICE_SHROOM,ACOFFEE_BEAN},1);
    auto previous=std::make_shared<std::optional<AAliveFilter<APlant>::Iterator>>();
    AConnect([]{return true;},[previous,first=true,stale=false,id=0LL,positive=0]()mutable{
        const auto* m=AGetMainObject();assert(m->EnemiesHidden()==bool(QA_FOG));
        if(first){
            first=false;
            auto view=m->ZombieTypeList();int known=0,unknown=0;
            for(int type=0;type<33;++type){
                auto expected=AvZNext::PreviewZombieType(type);
                if(expected){assert(view[type]==*expected);++known;}
                else {bool unavailable=false;try{(void)view[type];}catch(const std::runtime_error&){unavailable=true;}assert(unavailable);++unknown;}
            }
            assert(known>0&&unknown>0);
            std::cerr<<"FILTERQA native preview known="<<known<<" unknown="<<unknown<<'\n';
            if(QA_FOG){ACard(APUFF_SHROOM,1,4);id=AvZNext::LastRequestId();}
        }
        if(id){auto a=AvZNext::Ack(id);if(!a)return;assert(a->result=="planted");id=0;}
        std::function<bool(APlant*)> keep=[](APlant* p){return p->Hp()>0;};
        AAliveFilter inferred(keep);
        auto n=inferred.Size();if(n&&!previous->has_value())previous->emplace(inferred.begin());
        else if(previous->has_value()&&!stale){
            try{(void)(**previous)->Id();}catch(const std::logic_error&){stale=true;}assert(stale);
            std::cerr<<"FILTERQA native stale iterator rejected "<<m->GameClock()<<'\n';
        }
        std::vector<int> outer;
        for(auto& p:inferred){
            outer.push_back(p.Id());assert(inferred.Size()==n&&!inferred.Empty());
            size_t inner=0;for(auto& q:inferred){assert(q.Hp()>0);++inner;}assert(inner==n);
        }
        assert(outer.size()==n);
        if(n){auto it=std::ranges::find_if(inferred,[&](const APlant& p){return p.Id()==outer.back();});assert(it!=inferred.end()&&it->Id()==outer.back());}
        if(QA_FOG){
            bool unknown=false;try{(void)m->ZombieCount();}catch(const std::logic_error&){unknown=true;}assert(unknown);
            unknown=false;try{(void)aAliveZombieFilter.Size();}catch(const std::runtime_error&){unknown=true;}assert(unknown);
            if(ANowWave(false)>=1&&stale&&n>0){
                std::cerr<<"FILTERQA actual fog wave "<<ANowWave(false)<<" hidden count/iterate rejected, visible plants="<<n<<'\n';AvZNext::RequestStop();
            }
        }else{
            assert(m->ZombieCount()==m->ZombieTotal()&&static_cast<size_t>(m->ZombieCount())==aAliveZombieFilter.Size());
            if(m->ZombieCount()>0&&stale){
                auto z=static_cast<size_t>(m->ZombieCount());size_t observed=0;
                for(auto& entity:aAliveZombieFilter){assert(entity.Hp()>0);size_t inner=0;for(auto& q:aAliveZombieFilter){(void)q;++inner;}assert(inner==z);++observed;}
                assert(observed==z);
                if(++positive==20){std::cerr<<"FILTERQA actual visible plants "<<n<<" current zombies "<<z<<" twenty native frames\n";AvZNext::RequestStop();}
            }
        }
    });
}
