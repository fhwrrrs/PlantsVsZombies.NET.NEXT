// Independent, bounded coroutine for ordinary rebuild; all destructive and
// planting operations go through the stock native input/identity receipts.
#pragma once
namespace AvZNext {
struct CobRepairStatus {
    AGrid cell;
    int startedTick=-1,finishedTick=-1,newIdentity=-1;
    std::string phase="queued",detail;
    std::vector<long long> requests;
    bool Done()const{return phase=="completed"||phase=="failed"||phase=="aborted";}
    bool Succeeded()const{return phase=="completed";}
};
namespace Detail {
inline std::map<AGrid,std::shared_ptr<CobRepairStatus>> repairStatuses;
struct RepairShot {long long request;int identity;};
struct RepairGuard {
    std::shared_ptr<CobRepairStatus> state;
    ~RepairGuard() noexcept{
        r().repairingCobs.erase(state->cell);
        if(!state->Done())try{state->phase="aborted";state->detail="fight/coroutine ended before verified repair";}catch(...){}
    }
};
inline int repairTick(){r().requireFrame();return r().current->tick;}
inline void repairFail(CobRepairStatus& s,std::string why){
    s.phase="failed";s.detail=std::move(why);s.finishedTick=repairTick();
}
inline void repairSuccess(CobRepairStatus& s,int identity,std::string why){
    s.phase="completed";s.detail=std::move(why);s.newIdentity=identity;s.finishedTick=repairTick();
}
inline APlantType supportFor(AGrid cell){
    int scene=AGetMainObject()->Scene();
    if(scene==4||scene==5)return AFLOWER_POT;
    if((scene==2||scene==3)&&(cell.row==3||cell.row==4))return ALILY_PAD;
    if(scene>=0&&scene<=3)return static_cast<APlantType>(-1);
    throw std::logic_error("ordinary repair scene unavailable");
}
inline APlantType copyOf(APlantType t){
    if(t>=APEASHOOTER&&t<AIMITATOR&&static_cast<int>(t)<40)
        return static_cast<APlantType>(static_cast<int>(AM_PEASHOOTER)+static_cast<int>(t));
    return static_cast<APlantType>(-1);
}
inline std::optional<int> selectedCost(APlantType t){
    std::optional<int> best;
    for(auto k:{t,copyOf(t)}){
        if(k<0)continue;
        auto* seed=AGetSeedPtr(k);
        if(seed&&seed->ObservedCost()&&(!best||*seed->ObservedCost()<*best))best=seed->ObservedCost();
    }
    return best;
}
inline std::optional<APlantType> readySeed(APlantType t){
    std::optional<APlantType> best;
    int price=INT_MAX;
    for(auto k:{t,copyOf(t)}){
        if(k<0)continue;
        auto* seed=AGetSeedPtr(k);
        if(seed&&seed->CanPickUp()&&seed->ObservedCost()&&*seed->ObservedCost()<=AGetMainObject()->Sun()&&*seed->ObservedCost()<price){
            best=k;price=*seed->ObservedCost();
        }
    }
    return best;
}
inline bool foreignPlant(AGrid cell,APlantType wanted,APlantType support,std::optional<int> allowedCob={}){
    r().requireFrame();
    for(const auto& p:r().current->plants){
        if(p.Row()!=cell.row-1)continue;
        int col=p.Col()+1;
        bool in=col==cell.col||(p.Type()==ACOB_CANNON&&col+1==cell.col);
        if(!in)continue;
        if(p.Type()==ACOB_CANNON&&allowedCob&&p.Id()==*allowedCob)continue;
        if(p.Type()==wanted||p.Type()==support||p.Type()==APUMPKIN)continue;
        return true;
    }
    return false;
}
inline std::optional<int> repairBudget(AGrid cell,bool replacing){
    int budget=0;
    auto add=[&](APlantType type){
        auto c=selectedCost(type);
        if(!c||budget>INT_MAX-*c)return false;
        budget+=*c;return true;
    };
    for(int i=0;i<2;++i){
        AGrid spot{cell.row,cell.col+i};
        auto support=supportFor(spot);
        if(support>=0&&!AvZNext::Detail::PublicPlantPtr(spot.row,spot.col,support)&&!add(support))return std::nullopt;
        if((replacing||!AvZNext::Detail::PublicPlantPtr(spot.row,spot.col,AKERNEL_PULT))&&!add(AKERNEL_PULT))return std::nullopt;
    }
    // Current displayed upgrade cost conservatively includes the old cannon
    // in endless pricing. No implicit seed selection or free planting.
    if(!add(ACOB_CANNON))return std::nullopt;
    return budget;
}
inline bool explicitRejected(std::string_view result){
    return result=="expired-observation"||result=="occluded"||result=="seed-not-ready"||
        result=="cursor-busy"||result=="user-dragging";
}
inline void startRepair(AGrid cell,std::optional<RepairShot> shot){
    r().requireFrame();
    if(r().runningScope&&r().runningScope->stopped)throw std::logic_error("repair requires a live callback scope");
    if(!r().current->seedCostAvailable||!r().current->cobCooldownAvailable)
        throw std::logic_error("cannon repair requires --cobs --cob-cooldown --cob-repair");
    if(cell.row<1||cell.row>r().current->main.Rows()||cell.col<1||cell.col>8)
        throw std::invalid_argument("invalid repair source");
    (void)supportFor(cell);
    for(auto other:r().repairingCobs)if(other.row==cell.row&&std::abs(other.col-cell.col)<2)
        throw std::logic_error("overlapping cannon repairs");
    for(auto source:r().cobRequests)if(source.first.row==cell.row&&std::abs(source.first.col-cell.col)<2&&
        r().cobRequestPending(source.first)&&(!shot||source.second!=shot->request))
        throw std::logic_error("repair conflicts with queued cannon shot");
    auto state=std::make_shared<CobRepairStatus>();
    state->cell=cell;state->startedTick=repairTick();
    repairStatuses[cell]=state;r().repairingCobs.insert(cell);
    try{
        ACoLaunch([state,shot]()->ACoroutine{
            RepairGuard guard{state};
            AGrid cell=state->cell;
            const int deadline=state->startedTick>INT_MAX-12000?INT_MAX:state->startedTick+12000;
            state->phase="preflight";
            if(shot){
                co_await [=]{return AvZNext::Ack(shot->request)!=nullptr||repairTick()>=deadline;};
                auto* fired=AvZNext::Ack(shot->request);
                if(!fired||fired->result!="fired"){repairFail(*state,"latest shot not verified fired");co_return;}
                // Wait for stock projectile release. Native safe shovel also
                // independently rejects any still pre-release cannon.
                const int fireTick=fired->observedTick;
                state->phase="waiting-projectile";
                co_await [=]{auto* p=AvZNext::Detail::PublicPlantPtr(cell.row,cell.col,ACOB_CANNON);
                    return repairTick()>=deadline||!p||p->Id()!=shot->identity||
                        (repairTick()>=fireTick+205&&AGetCobRecoverTime(p)>=0);};
                auto* p=AvZNext::Detail::PublicPlantPtr(cell.row,cell.col,ACOB_CANNON);
                if(!p||p->Id()!=shot->identity||repairTick()>=deadline){
                    repairFail(*state,"original cannon lost or replaced before safe shovel");co_return;
                }
                auto budget=repairBudget(cell,true);
                if(!budget||*budget>AGetMainObject()->Sun()){
                    repairFail(*state,"selected repair cards/visible budget insufficient; original cannon kept");co_return;
                }
                for(int k=0;k<2;++k)if(foreignPlant({cell.row,cell.col+k},AKERNEL_PULT,supportFor({cell.row,cell.col+k}),shot->identity)){
                    repairFail(*state,"foreign plant at repair cell; original cannon kept");co_return;
                }
                state->phase="shoveling";
                long long id=r().emitCobShovel(cell,shot->identity);state->requests.push_back(id);
                co_await [=]{return AvZNext::Ack(id)!=nullptr||repairTick()>=deadline;};
                auto* ack=AvZNext::Ack(id);
                if(!ack||ack->result!="shoveled"){repairFail(*state,"safe shovel rejected: "+(ack?ack->result:"timeout"));co_return;}
            }else{
                if(auto* cob=AvZNext::Detail::PublicPlantPtr(cell.row,cell.col,ACOB_CANNON)){
                    repairSuccess(*state,cob->Id(),"already existing cannon; no new planting");co_return;
                }
                auto budget=repairBudget(cell,false);
                if(!budget||*budget>AGetMainObject()->Sun()){
                    repairFail(*state,"selected plant cards/visible budget insufficient");co_return;
                }
            }
            struct Step {AGrid cell;APlantType plant;};
            std::vector<Step> steps;
            for(int i=0;i<2;++i){
                AGrid spot{cell.row,cell.col+i};auto support=supportFor(spot);
                if(support>=0)steps.push_back({spot,support});
                steps.push_back({spot,AKERNEL_PULT});
            }
            steps.push_back({cell,ACOB_CANNON});
            for(auto step:steps){
                state->phase=step.plant==ACOB_CANNON?"upgrading":step.plant==AKERNEL_PULT?"planting-kernels":"planting-support";
                int retries=0;
                while(!AvZNext::Detail::PublicPlantPtr(step.cell.row,step.cell.col,step.plant)){
                    if(repairTick()>=deadline){repairFail(*state,"repair deadline while waiting for seed/cell");co_return;}
                    // A cannon upgrade consumes its two actual kernel plants;
                    // no other plant is silently removed.
                    if(step.plant==ACOB_CANNON){
                        if(!AvZNext::Detail::PublicPlantPtr(cell.row,cell.col,AKERNEL_PULT)||!AvZNext::Detail::PublicPlantPtr(cell.row,cell.col+1,AKERNEL_PULT)){
                            repairFail(*state,"kernel prerequisites lost before upgrade");co_return;
                        }
                    }else if(foreignPlant(step.cell,step.plant,supportFor(step.cell))){
                        repairFail(*state,"foreign plant occupies requested repair cell");co_return;
                    }
                    auto seed=readySeed(step.plant);
                    if(!seed){co_await 1;continue;}
                    ACard(*seed,step.cell.row,static_cast<float>(step.cell.col));
                    long long id=AvZNext::LastRequestId();state->requests.push_back(id);
                    co_await [=]{return AvZNext::Ack(id)!=nullptr||repairTick()>=deadline;};
                    auto* ack=AvZNext::Ack(id);
                    if(!ack){repairFail(*state,"planting acknowledgement timeout");co_return;}
                    if(ack->result!="planted"){
                        if(explicitRejected(ack->result)&&++retries<=6){co_await 1;continue;}
                        repairFail(*state,"ordinary planting rejected: "+ack->result);co_return;
                    }
                    // An imitation card is not a real kernel/support until
                    // its stock morph completes. Never assume that dispatch
                    // already created the desired plant or skip cooldown.
                    co_await 1; // ensure subsequent native observation after receipt
                    co_await [=]{return AvZNext::Detail::PublicPlantPtr(step.cell.row,step.cell.col,step.plant)!=nullptr||
                        (!AvZNext::Detail::PublicPlantPtr(step.cell.row,step.cell.col,AIMITATOR))||repairTick()>=deadline;};
                    if(!AvZNext::Detail::PublicPlantPtr(step.cell.row,step.cell.col,step.plant)){
                        repairFail(*state,"planted prerequisite lost or no verified morph");co_return;
                    }
                }
            }
            auto* result=AvZNext::Detail::PublicPlantPtr(cell.row,cell.col,ACOB_CANNON);
            if(!result||(shot&&result->Id()==shot->identity)){
                repairFail(*state,"unverified rebuilt cannon identity");co_return;
            }
            repairSuccess(*state,result->Id(),"new native cannon observed after legal input receipts");
        });
    }catch(...){r().repairingCobs.erase(cell);state->phase="aborted";state->detail="repair task launch failed";throw;}
}
} // namespace Detail
inline std::shared_ptr<const CobRepairStatus> CobRepairFor(int row,int col){
    auto i=Detail::repairStatuses.find({row,col});
    return i==Detail::repairStatuses.end()?nullptr:i->second;
}
} // namespace AvZNext
inline void ACobManager::Plant(int row,int col){AvZNext::Detail::startRepair({row,col},std::nullopt);}
inline void ACobManager::FixLatest(){
    if(!latest_)throw std::logic_error("FixLatest requires a submitted managed cannon shot");
    AvZNext::Detail::startRepair(latest_->source,AvZNext::Detail::RepairShot{latest_->request,latest_->identity});
}
