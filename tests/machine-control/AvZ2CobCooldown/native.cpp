#include "avz.h"
#include <cassert>

// Independent controller with two preset stock cannons. Validate every sampled
// observed cooldown against the eventual actual native ready-to-fire receipt.
void AScript(){
    aCobManager.SetList({{5,3},{1,3}}); // reverse order: earliest must override this list
    aCobManager.SetSequentialMode(ACobManager::PRIORITY);
    static long long fire1=0,fire2=0,recover1=0,recover2=0;
    static bool scheduled=false,chosen1=false,chosen2=false;
    static std::array<int,2> predicted{-1,-1},samples{0,0},unknown{0,0};
    static std::array<int,2> firstPred{-1,-1};
    static int retries=0;
    // Disposable preset intentionally has two naked cobs. Actual wave RNG
    // may destroy them pre-reload. Protect them with ordinary selected cards
    // and observed seed readiness; no fixture edits or artificial spawn control.
    static long long defensePending=0;
    static std::array<std::pair<AGrid,APlantType>,4> defense{{
        {{1,6},APEASHOOTER},{{5,6},APEASHOOTER},{{1,7},AWALL_NUT},{{5,7},AWALL_NUT}}};
    static std::array<bool,4> done{};
    static int defenseIndex=-1;
    AConnect([]{return AGetMainObject()->GameClock()>800;},[]{
        if(defensePending){
            auto* ack=AvZNext::Ack(defensePending);
            if(!ack)return;
            if(ack->result=="planted")done[static_cast<std::size_t>(defenseIndex)]=true;
            else if(ack->result!="expired-observation"&&ack->result!="occluded"&&ack->result!="seed-not-ready")throw std::runtime_error("legal defense rejected: "+ack->result);
            defensePending=0;
        }
        for(std::size_t i=0;i<defense.size();++i){
            if(done[i])continue;
            auto [grid,seed]=defense[i];
            if(AGetPlantPtr(grid.row,grid.col,seed)){done[i]=true;continue;}
            if(!AIsSeedUsable(seed)||AGetPlantPtr(grid.row,grid.col))continue;
            ACard(seed,grid.row,grid.col);defensePending=AvZNext::LastRequestId();defenseIndex=static_cast<int>(i);
            break;
        }
    });

    AConnect([]{return !scheduled&&AGetMainObject()->GameClock()>700;},[]{
        auto* a=AGetPlantPtr(1,3,ACOB_CANNON);auto* b=AGetPlantPtr(5,3,ACOB_CANNON);
        if(!a||!b||AGetCobRecoverTime(a)!=0||AGetCobRecoverTime(b)!=0)return;
        fire1=AvZNext::ScheduleRawFire(ATime(1,-95),1,3,2,7.70f);
        fire2=AvZNext::ScheduleRawFire(ATime(1,-90),5,3,4,8.8f);
        scheduled=true;
    });
    AConnect([]{return scheduled;},[]{
        int tick=AGetMainObject()->GameClock();
        for(int i=0;i<2;++i){
            long long first=i==0?fire1:fire2,second=i==0?recover1:recover2;
            auto* ack=AvZNext::Ack(first);
            if(!ack)continue;
            if(ack->result!="fired")throw std::logic_error("initial exact cannon shot rejected: "+ack->result);
            if(second&&AvZNext::Ack(second)&&AvZNext::Ack(second)->result=="fired")continue;
            // Once the predicted deadline is reached, the reserved native
            // cannon may already have begun the next reload before its ACK
            // arrives. Compare actual receipt to this deadline separately.
            if(second&&predicted[i]>=0&&tick>=predicted[i])continue;
            auto* p=AGetPlantPtr(i==0?1:5,3,ACOB_CANNON);
            if(!p){std::cerr<<"CDQA cannon lost naturally row="<<(i==0?1:5)<<" samples="<<samples[i]<<" predicted="<<predicted[i]<<'\n';throw std::runtime_error("native cannon removed before natural recovery");}
            int cd=AGetCobRecoverTime(p);
            assert(cd==AGetCobRecoverTime(AGetPlantIndex(i==0?1:5,3,ACOB_CANNON)));
            if(cd<0){++unknown[i];continue;}
            if(cd==0)continue;
            if(firstPred[i]<0){firstPred[i]=tick+cd;std::cerr<<"CDQA first "<<i<<" at="<<tick<<" cd="<<cd<<" ready="<<firstPred[i]<<'\n';}
            if(predicted[i]<0)predicted[i]=tick+cd;
            if(predicted[i]!=tick+cd){
                std::cerr<<"CDQA mismatch "<<i<<" tick="<<tick<<" cd="<<cd<<" expected="<<predicted[i]<<'\n';
                throw std::runtime_error("cooldown projection drift");
            }
            ++samples[i];
        }
    });
    AConnect([]{return scheduled&&AvZNext::Ack(fire1)&&AvZNext::Ack(fire2)&&!chosen1;},[]{
        if(recover1){
            auto* r=AvZNext::Ack(recover1);
            if(!r||r->result!="expired-observation")return;
            assert(++retries<=5);
            recover1=0;
        }
        auto a=AGetPlantPtr(1,3,ACOB_CANNON),b=AGetPlantPtr(5,3,ACOB_CANNON);
        assert(a&&b);
        auto l=aCobManager.GetRecoverList();
        if(l.size()!=2||l[0].recoverTime<=0||l[1].recoverTime<=0)return;
        assert(l[0].ptr==a&&l[1].ptr==b);
        assert(l[0].recoverTime<l[1].recoverTime&&aCobManager.GetRecoverPtr()==a);
        int ix=aCobManager.RecoverFire(2,7.7f);
        assert(ix==1);recover1=AvZNext::LastRequestId();chosen1=true;
        std::cerr<<"CDQA earliest source R1C3 remaining="<<l[0].recoverTime<<" other="<<l[1].recoverTime<<'\n';
    });
    AConnect([]{return chosen1&&!chosen2;},[]{
        auto* a=AGetPlantPtr(1,3,ACOB_CANNON);auto* b=AGetPlantPtr(5,3,ACOB_CANNON);
        assert(a&&b);
        auto l=aCobManager.GetRecoverList();
        if(l.size()!=2||l[0].recoverTime!=-1||l[0].ptr!=nullptr||l[1].ptr!=b||l[1].recoverTime<=0)return;
        assert(aCobManager.GetRecoverPtr()==b);
        assert(aCobManager.RecoverFire(4,8.8f)==0);
        recover2=AvZNext::LastRequestId();chosen2=true;
    });
    // Fresh-frame retry only for an explicit expired request; never repeat
    // an executed or ambiguous legal action.
    AConnect([]{return recover1&&AvZNext::Ack(recover1)&&AvZNext::Ack(recover1)->result=="expired-observation";},[]{
        assert(++retries<=5);
        aCobManager.SetSequentialMode(ACobManager::SPACE);aCobManager.SetNext(2);
        assert(aCobManager.RecoverFire(2,7.7f)==1);recover1=AvZNext::LastRequestId();
        aCobManager.SetSequentialMode(ACobManager::PRIORITY);
    });
    AConnect([]{return recover2&&AvZNext::Ack(recover2)&&AvZNext::Ack(recover2)->result=="expired-observation";},[]{
        assert(++retries<=5);
        aCobManager.SetSequentialMode(ACobManager::SPACE);aCobManager.SetNext(1);
        assert(aCobManager.RecoverFire(4,8.8f)==0);recover2=AvZNext::LastRequestId();
        aCobManager.SetSequentialMode(ACobManager::PRIORITY);
    });
    AConnect([]{return recover1&&recover2&&AvZNext::Ack(recover1)&&AvZNext::Ack(recover2)&&AvZNext::Pending()==0;},[]{
        auto* a=AvZNext::Ack(recover1);auto* b=AvZNext::Ack(recover2);
        assert(a->result=="fired"&&b->result=="fired");
        assert(samples[0]>100&&samples[1]>100&&unknown[0]==0&&unknown[1]==0);
        assert(a->observedTick==predicted[0]&&b->observedTick==predicted[1]);
        std::cerr<<"CDQA COMPLETE samples="<<samples[0]<<','<<samples[1]<<" unknown="<<unknown[0]<<','<<unknown[1]
                 <<" predicted="<<predicted[0]<<','<<predicted[1]<<" ready-ack="<<a->observedTick<<','<<b->observedTick<<'\n';
        AvZNext::RequestStop();
    });
}
