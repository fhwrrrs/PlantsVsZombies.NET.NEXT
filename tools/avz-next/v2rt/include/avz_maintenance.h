#pragma once
// Ordinary, public-observation-only maintenance. Independent implementation;
// no original injected memory layout, game timer writes or source reproduction.
namespace AvZNext {
struct MaintenanceStatus {
    std::string phase="idle",detail;
    long long request=0;
    int completed=0;
    AGrid target{0,0};
};
namespace Detail {
inline void maintenanceGrid(AGrid g){
    if(g.row<1||g.row>6||g.col<1||g.col>9)throw std::invalid_argument("invalid maintenance grid");
}
inline std::vector<AGrid> maintenanceList(const std::vector<AGrid>& cells){
    if(cells.size()>54)throw std::invalid_argument("maintenance cell list too large");
    std::vector<AGrid> result;result.reserve(cells.size());
    for(auto g:cells){maintenanceGrid(g);if(std::find(result.begin(),result.end(),g)!=result.end())throw std::invalid_argument("duplicate maintenance grid");result.push_back(g);}
    return result;
}
inline void eraseGrid(std::vector<AGrid>& list,AGrid g){maintenanceGrid(g);std::erase(list,g);}
inline void moveGrid(std::vector<AGrid>& list,const std::vector<AGrid>& cells,bool top){
    auto chunk=maintenanceList(cells);auto next=list;
    for(auto g:chunk)std::erase(next,g);
    if(next.size()+chunk.size()>54)throw std::invalid_argument("maintenance cell list too large");
    next.insert(top?next.begin():next.end(),chunk.begin(),chunk.end());list=std::move(next);
}
inline bool maintenanceVisibleLegal(int type,AGrid g){
    return AAsm::GetPlantRejectType(type,g.row-1,g.col-1)==AAsm::NIL;
}
inline bool maintenanceCard(int type){auto* s=AGetSeedPtr(type);return s&&s->CanPickUp();}
inline int maintenanceTick(){return AGetMainObject()->GameClock();}
inline bool mushroom(int t){return (t>=APUFF_SHROOM&&t<=ADOOM_SHROOM)||t==ASEA_SHROOM||t==AMAGNET_SHROOM;}
}
}
class AIceFiller : public ATickRunnerWithNoStart {
    using StateStatus=AvZNext::MaintenanceStatus;
    struct State {
        std::vector<AGrid> cells,temp;
        std::vector<int> order{AICE_SHROOM,AM_ICE_SHROOM};
        StateStatus status;
        long long pending=0;
        bool coffee=false,wasTemporary=false;
        int checkAfter=0;
    };
    std::shared_ptr<State> state=std::make_shared<State>();
    // Independent token for scheduled borrowers; changing the cell state
    // does not extend or shorten this owning runner lifetime.
    std::shared_ptr<const int> lifetime=std::make_shared<const int>(0);
    static bool ValidScene(){int scene=AGetMainObject()->Scene();return scene==0||scene==2||scene==4;}
    static void issue(State& s,AGrid g,int type,bool coffee){
        if(coffee){auto* p=AvZNext::Detail::PublicPlantPtr(g.row,g.col,AICE_SHROOM);if(!p)throw std::logic_error("ice identity absent");s.pending=AvZNext::Detail::r().emitCoffee(g,AICE_SHROOM,p->Id());}
        else {ACard(static_cast<APlantType>(type),g.row,static_cast<float>(g.col));s.pending=AvZNext::LastRequestId();}
        s.status={coffee?"coffee-pending":"plant-pending",{},s.pending,s.status.completed,g};s.coffee=coffee;
        s.wasTemporary=std::find(s.temp.begin(),s.temp.end(),g)!=s.temp.end();
    }
    static bool reconcile(State& s){
        if(!s.pending)return true;
        auto* ack=AvZNext::Ack(s.pending);if(!ack)return false;
        s.pending=0;s.status.phase=ack->result=="planted"?(s.coffee?"coffee-accepted":"ice-accepted"):"rejected";
        s.status.detail=ack->result;
        if(ack->result=="planted"){
            ++s.status.completed;
            if(s.coffee&&s.wasTemporary)std::erase(s.temp,s.status.target);
        }
        // No busy-loop retries on the same public tick.
        s.checkAfter=AvZNext::Detail::maintenanceTick()+1;
        return false;
    }
    static void run(State& s){
        if(!ValidScene()){s.status.phase="unavailable";s.status.detail="ordinary daytime ice storage only";return;}
        if(!reconcile(s)||AvZNext::Detail::maintenanceTick()<s.checkAfter)return;
        int seed=-1;for(int type:s.order)if(AvZNext::Detail::maintenanceCard(type)){seed=type;break;}
        if(seed<0){if(s.status.phase=="idle")s.status.detail="no ready or affordable selected ice card";return;}
        auto fill=[&](const std::vector<AGrid>& cells){
            for(auto g:cells){
                if(AvZNext::Detail::maintenanceVisibleLegal(AICE_SHROOM,g)&&!AvZNext::Detail::PublicPlantPtr(g.row,g.col,AICE_SHROOM)){
                    issue(s,g,seed,false);return true;
                }
            }
            return false;
        };
        if(!fill(s.temp))fill(s.cells);
    }
    void coffee(std::optional<AGrid> preferred){
        auto& s=*state;
        if(IsStopped()||IsPaused()){s.status.phase="rejected";s.status.detail="ice filler paused/stopped";return;}
        AvZNext::Detail::r().requireFrame();
        if(!ValidScene()||!reconcile(s)||s.pending||!AvZNext::Detail::maintenanceCard(ACOFFEE_BEAN)){
            s.status.detail="coffee unavailable or ordinary operation pending";return;
        }
        auto wake=[&](AGrid g){
            auto* p=AvZNext::Detail::PublicPlantPtr(g.row,g.col,AICE_SHROOM);
            if(!p||!p->IsSleeping()||!AvZNext::Detail::maintenanceVisibleLegal(ACOFFEE_BEAN,g))return false;
            issue(s,g,ACOFFEE_BEAN,true);return true;
        };
        auto contains=[&](AGrid g){return std::find(s.cells.begin(),s.cells.end(),g)!=s.cells.end()||std::find(s.temp.begin(),s.temp.end(),g)!=s.temp.end();};
        if(preferred&&contains(*preferred)&&wake(*preferred))return;
        for(auto it=s.temp.rbegin();it!=s.temp.rend();++it)if(wake(*it))return;
        for(auto it=s.cells.rbegin();it!=s.cells.rend();++it)if(wake(*it))return;
        s.status.phase="rejected";s.status.detail="no visible legal dormant ice";
    }
public:
    void ResetRoundState(){Stop();state=std::make_shared<State>();lifetime=std::make_shared<const int>(0);}
    void Start(const std::vector<AGrid>& cells){
        if(!IsStopped())throw std::logic_error("ice filler already running");
        auto next=std::make_shared<State>();next->cells=AvZNext::Detail::maintenanceList(cells);if(next->cells.empty())throw std::invalid_argument("empty ice list");
        state=next;_Start([next]{run(*next);},ONLY_FIGHT,-1);
    }
    void SetList(const std::vector<AGrid>& cells){state->cells=AvZNext::Detail::maintenanceList(cells);}
    const std::vector<AGrid>& GetList()const{return state->cells;}
    void EraseFromList(int r,int c){AvZNext::Detail::eraseGrid(state->cells,{r,c});}
    void EraseFromList(const std::vector<AGrid>& cells){for(auto g:AvZNext::Detail::maintenanceList(cells))AvZNext::Detail::eraseGrid(state->cells,g);}
    void MoveToListTop(int r,int c){MoveToListTop({{r,c}});}
    void MoveToListTop(const std::vector<AGrid>& cells){AvZNext::Detail::moveGrid(state->cells,cells,true);}
    void MoveToListBottom(int r,int c){MoveToListBottom({{r,c}});}
    void MoveToListBottom(const std::vector<AGrid>& cells){AvZNext::Detail::moveGrid(state->cells,cells,false);}
    void SetIceSeedList(const std::vector<int>& seeds){
        if(IsStopped()||seeds.empty()||seeds.size()>2||std::any_of(seeds.begin(),seeds.end(),[](int t){return t!=AICE_SHROOM&&t!=AM_ICE_SHROOM;})||
            (seeds.size()==2&&seeds[0]==seeds[1]))throw std::invalid_argument("invalid ice seed order or filler stopped");
        state->order=seeds;
    }
    void SetTempPositions(const std::vector<AGrid>& cells){state->temp=AvZNext::Detail::maintenanceList(cells);}
    void AddTempPosition(int r,int c){AvZNext::Detail::moveGrid(state->temp,{{r,c}},false);}
    std::weak_ptr<const int> Lifetime()const noexcept{return lifetime;}
    void Coffee(){coffee(std::nullopt);}
    void Coffee(int r,int c){AvZNext::Detail::maintenanceGrid({r,c});coffee(AGrid{r,c});}
    StateStatus Status()const{return state->status;}
};
inline AIceFiller aIceFiller;
class APlantFixer : public ATickRunnerWithNoStart {
    using StateStatus=AvZNext::MaintenanceStatus;
    struct State {
        std::vector<AGrid> cells;
        StateStatus status;
        int type=-1,fixHp=150,oldHp=-1,oldIdentity=-1,deadline=0;
        bool autoList=false,useCoffee=false,coffeePending=false,verify=false;
        long long pending=0;
    };
    std::shared_ptr<State> state=std::make_shared<State>();
    static bool valid(int t){
        // Base permanent plants only. Upgrades, one-shot explosives and coffee
        // are different operations, not a generic HP fixer.
        return t>=0&&t<40&&t!=ACHERRY_BOMB&&t!=APOTATO_MINE&&t!=ASQUASH&&t!=ADOOM_SHROOM&&t!=AICE_SHROOM&&
            t!=AJALAPENO&&t!=ABLOVER&&t!=ATANGLE_KELP&&t!=ACOFFEE_BEAN&&t!=AGRAVE_BUSTER;
    }
    static void run(State& s){
        using namespace AvZNext::Detail;
        if(s.autoList){
            s.cells.clear();for(auto& p:AvZNext::Detail::r().current->plants)if(p.Type()==s.type)s.cells.push_back({p.Row()+1,p.Col()+1});
            s.cells=maintenanceList(s.cells);s.autoList=false;
        }
        if(s.pending){
            auto* ack=AvZNext::Ack(s.pending);if(!ack)return;
            s.pending=0;s.status.detail=ack->result;
            if(ack->result!="planted"){s.status.phase="rejected";s.verify=false;s.coffeePending=false;return;}
            if(s.coffeePending){s.status.phase="completed";++s.status.completed;s.coffeePending=false;s.verify=false;return;}
            s.verify=true;s.status.phase="verify-native-plant";s.deadline=maintenanceTick()+1000;
        }
        if(s.verify){
            auto* p=AvZNext::Detail::PublicPlantPtr(s.status.target.row,s.status.target.col,s.type);
            if(!p||p->Hp()<=s.oldHp){if(maintenanceTick()>=s.deadline){s.verify=false;s.status.phase="rejected";s.status.detail="native replacement not observed";}return;}
            if(s.useCoffee&&mushroom(s.type)&&p->IsSleeping()){
                if(!maintenanceCard(ACOFFEE_BEAN)||!maintenanceVisibleLegal(ACOFFEE_BEAN,s.status.target)){
                    if(maintenanceTick()>=s.deadline){s.verify=false;s.status.phase="rejected";s.status.detail="plant repaired but ordinary coffee unavailable";}
                    return;
                }
                s.pending=r().emitCoffee(s.status.target,s.type,p->Id());s.status.request=s.pending;s.coffeePending=true;s.status.phase="coffee-pending";return;
            }
            s.verify=false;s.status.phase="completed";s.status.detail="actual plant health observed";++s.status.completed;return;
        }
        int seed=maintenanceCard(s.type)?s.type:(maintenanceCard(AM_PEASHOOTER+s.type)?AM_PEASHOOTER+s.type:-1);
        if(seed<0){if(s.status.phase=="idle")s.status.detail="no ready or affordable selected replacement card";return;}
        for(auto g:s.cells){
            auto* p=AvZNext::Detail::PublicPlantPtr(g.row,g.col,s.type);if(p&&p->Hp()>s.fixHp)continue;
            // Never shovel to manufacture a legal cell. Stock first-aid or an
            // actually vacant cell must be legal under native placement rules.
            if(!maintenanceVisibleLegal(s.type,g)){
                s.status.phase="unavailable";s.status.detail="native placement/first aid unavailable; existing plants kept";continue;
            }
            s.oldHp=p?p->Hp():-1;s.oldIdentity=p?p->Id():-1;
            ACard(static_cast<APlantType>(seed),g.row,static_cast<float>(g.col));s.pending=AvZNext::LastRequestId();
            s.status={"plant-pending",{},s.pending,s.status.completed,g};return;
        }
    }
public:
    void ResetRoundState(){Stop();state=std::make_shared<State>();}
    void Start(int type,const std::vector<AGrid>& cells={},int fixHp=150){
        if(!IsStopped()||!valid(type)||fixHp<0||fixHp>100000)throw std::invalid_argument("unsupported fixer type/threshold or already running");
        auto next=std::make_shared<State>();next->type=type;next->fixHp=fixHp;next->useCoffee=state->useCoffee;next->cells=AvZNext::Detail::maintenanceList(cells);next->autoList=cells.empty();
        state=next;_Start([next]{run(*next);},ONLY_FIGHT,-1);
    }
    void SetList(const std::vector<AGrid>& cells){state->cells=AvZNext::Detail::maintenanceList(cells);state->autoList=false;}
    const std::vector<AGrid>& GetList()const{return state->cells;}
    void EraseFromList(int r,int c){AvZNext::Detail::eraseGrid(state->cells,{r,c});}
    void EraseFromList(const std::vector<AGrid>& cells){for(auto g:AvZNext::Detail::maintenanceList(cells))AvZNext::Detail::eraseGrid(state->cells,g);}
    void MoveToListTop(int r,int c){MoveToListTop({{r,c}});}
    void MoveToListTop(const std::vector<AGrid>& cells){AvZNext::Detail::moveGrid(state->cells,cells,true);}
    void MoveToListBottom(int r,int c){MoveToListBottom({{r,c}});}
    void MoveToListBottom(const std::vector<AGrid>& cells){AvZNext::Detail::moveGrid(state->cells,cells,false);}
    void AutoSetList(){state->autoList=true;}
    void AutoGetList(){AutoSetList();}
    void SetHp(int hp){if(hp<0||hp>100000)throw std::invalid_argument("invalid fixer health threshold");state->fixHp=hp;}
    void SetIsUseCoffee(bool use){state->useCoffee=use;}
    StateStatus Status()const{return state->status;}
};
inline APlantFixer aPlantFixer;
