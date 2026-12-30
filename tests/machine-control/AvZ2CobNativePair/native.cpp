#include <avz.h>
#include <cassert>
#include <iostream>
void AScript(){
    aCobManager.SetList({{5,3},{1,3}});
    aCobManager.SetSequentialMode(ACobManager::SPACE);
    static std::array<long long,2> first{}, second{};
    static std::array<int,2> identities{}, predicted{};
    static int start=-1;
    static bool recovering=false;
    static bool planted=false;
    static long long defense=0;
    static int done=-1;
    AConnect([]{return true;},[]{
        const auto tick=AGetMainObject()->GameClock();
        // Legal initial defense via ordinary cards; no fixture edits.
        if(defense){
            if(auto* ack=AvZNext::Ack(defense)){
                if(ack->result=="planted") ++done;
                defense=0;
            }
        }
        if(!defense&&done<3){
            static const std::array<AGrid,4> cells{{{1,7},{5,7},{1,6},{5,6}}};
            const auto g=cells[done+1]; const auto seed=done<1?AWALL_NUT:APEASHOOTER;
            if(AGetPlantPtr(g.row,g.col,seed)){++done;}
            else if(AIsSeedUsable(seed)){ACard(seed,g.row,g.col);defense=AvZNext::LastRequestId();}
        }
        auto* a=AGetPlantPtr(5,3,ACOB_CANNON);
        auto* b=AGetPlantPtr(1,3,ACOB_CANNON);
        if(start<0){
            if(!a||!b||AGetCobRecoverTime(a)!=0||AGetCobRecoverTime(b)!=0)return;
            identities={a->Id(),b->Id()};
            assert(aCobManager.GetUsablePtr()==a);
            start=tick;
            assert(aCobManager.Fire(4,8.869f)==0);first[0]=AvZNext::LastRequestId();
            assert(aCobManager.GetUsablePtr()==b);
            assert(aCobManager.Fire(2,7.71f)==1);first[1]=AvZNext::LastRequestId();
            assert(aCobManager.Fire(2,7.71f)==-1);
            std::cerr<<"PAIR initial tick="<<tick<<" ids="<<identities[0]<<","<<identities[1]<<" req="<<first[0]<<","<<first[1]<<'\n';
            return;
        }
        if(!a||!b)throw std::runtime_error("fixture cannon lost naturally");
        assert(a->Id()==identities[0]&&b->Id()==identities[1]);
        if(!recovering){
            for(auto rid:first){auto* q=AvZNext::Ack(rid);if(!q)return;assert(q->result=="fired"&&q->observedTick==start);}
            const auto ca=AGetCobRecoverTime(a),cb=AGetCobRecoverTime(b);
            if(ca<=0||cb<=0)return;
            predicted={tick+ca,tick+cb};
            aCobManager.SetSequentialMode(ACobManager::PRIORITY);
            auto list=aCobManager.GetRecoverList();
            assert(list.size()==2&&list[0].ptr==a&&list[1].ptr==b&&list[0].recoverTime==list[1].recoverTime);
            assert(aCobManager.RecoverFire(4,8.869f)==0);second[0]=AvZNext::LastRequestId();
            assert(aCobManager.GetRecoverPtr()==b);
            assert(aCobManager.RecoverFire(2,7.71f)==1);second[1]=AvZNext::LastRequestId();
            assert(aCobManager.GetRecoverPtr()==nullptr);
            recovering=true;
            std::cerr<<"PAIR queued recovery tick="<<tick<<" ready="<<predicted[0]<<","<<predicted[1]<<" req="<<second[0]<<","<<second[1]<<'\n';
        }
        if(recovering){
            if(!planted){
                for(int i=0;i<2;++i){auto* q=AvZNext::Ack(second[i]);if(!q)return;assert(q->result=="fired"&&q->observedTick==predicted[i]);}
                planted=true;
                std::cerr<<"PAIR recovered actual="<<AvZNext::Ack(second[0])->observedTick<<","<<AvZNext::Ack(second[1])->observedTick<<'\n';
            }
            if(planted&&tick>std::max(predicted[0],predicted[1])+420&&AvZNext::Pending()==0)AvZNext::RequestStop();
        }
    });
}
