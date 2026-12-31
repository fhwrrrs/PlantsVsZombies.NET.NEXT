// Independent NEXT ordinary-input cannon adapter. No original implementation
// or private pointers. Returns identify local dispatch, not native success.
#pragma once
// Snapshot index/pointer overloads (not original engine memory indexes).
inline int AGetCobRecoverTime(APlant* cob){
    auto& rt=AvZNext::Detail::r();rt.requireFrame();
    if(!cob)return INT_MIN;
    for(auto& p:rt.current->plants)if(&p==cob&&p.Type()==ACOB_CANNON){
        if(p.ObservedCobReady()==true)return 0;
        if(auto remaining=p.ObservedCobCooldown())return *remaining;
        return -1;
    }
    if(rt.current->originalFullPlantView){
        for(const auto& q:rt.current->originalFullPlants)if(&q==cob&&q.Type()==ACOB_CANNON){
            for(auto& p:rt.current->plants)if(p.Id()==q.Id()&&p.Type()==q.Type()&&p.Row()==q.Row()&&p.Col()==q.Col())
                return AGetCobRecoverTime(&p);
            break;
        }
    }
    return INT_MIN;
}
inline int AGetCobRecoverTime(int index){
    auto& rt=AvZNext::Detail::r();rt.requireFrame();
    if(index<0||static_cast<std::size_t>(index)>=rt.current->ScriptPlants().size())return INT_MIN;
    return AGetCobRecoverTime(&rt.current->ScriptPlants()[static_cast<std::size_t>(index)]);
}
namespace AvZNext::Detail {
inline int CobAimColumn(float col){
    if(!std::isfinite(col)||col<.5f||col>9.5f)throw std::invalid_argument("invalid cannon target column");
    // Preserve original observable map cell-to-logical-pixel truncation
    // using the existing hundredth-column wire. More than two input
    // decimals can be meaningful (e.g. 8.8625); don't round col first.
    const int pixel=static_cast<int>(static_cast<double>(col)*80.0+.001);
    const int close=static_cast<int>(std::round(col*100.0));
    for(int d: {0,-1,1,-2,2}){
        const int wire=close+d;
        if(wire>=50&&wire<=950&&static_cast<int>(std::round(.8*wire))==pixel)return wire;
    }
    throw std::invalid_argument("cannon target pixel unavailable");
}
}
class ACobManager {
public:
    enum SequentialMode{TIME,SPACE,PRIORITY};
    struct FireDrop{int cobRow,cobCol,dropRow;float dropCol;};
    struct RecoverInfo{APlant* ptr;int recoverTime;};
private:
    std::vector<AGrid> list_;
    SequentialMode mode_;
    std::size_t next_=0;
    bool auto_=true;
    struct Latest{AGrid source;int identity;long long request;};
    std::optional<Latest> latest_;
    // Stock NEXT no-collision roof path: release on update205, projectile
    // advances 88 upward (-8 until -704), then 84 downward (> -40).
    // The projectile updates on creation; the next observation of its
    // removal is one tick after actual in-engine impact. Native effect
    // evidence: 375 from fire, 376 next observation. Original nominal
    // roof horizon is 387cs. Never change native projectile physics.
    static constexpr int RoofNominal=205+88+84-2;
    static constexpr int RoofDelay=387-RoofNominal;
    void remember(AGrid g,long long request){
        auto* p=ptr(g);
        if(!p)throw std::logic_error("submitted cannon disappeared from current observation");
        latest_=Latest{g,p->Id(),request};
    }

    static auto& r(){return AvZNext::Detail::r();}
    static void observed(){r().requireFrame();if(!r().current->cobReadyAvailable)throw std::logic_error("cob observations require --cobs");}
    static void check(AGrid g){if(g.row<1||g.row>6||g.col<1||g.col>8)throw std::invalid_argument("invalid two-cell cannon source");}
    static int aim(float col){return AvZNext::Detail::CobAimColumn(col);}
    static APlant* ptr(AGrid g){return AvZNext::Detail::PublicPlantPtr(g.row,g.col,ACOB_CANNON);}
    static bool usable(AGrid g){auto* p=ptr(g);return p&&p->ObservedCobReady()==true&&!r().cobReserved(g);}
    void sync(){
        observed();
        if(!auto_)return;
        list_.clear();
        for(auto& p:r().current->plants)if(p.Type()==ACOB_CANNON&&p.ObservedCobReady().has_value())list_.push_back({p.Row()+1,p.Col()+1});
        std::sort(list_.begin(),list_.end());list_.erase(std::unique(list_.begin(),list_.end()),list_.end());
        next_=0;auto_=false;
    }
    std::vector<std::size_t> candidates(){
        sync();std::vector<std::size_t> out;
        for(std::size_t j=0;j<list_.size();++j){
            auto i=mode_==PRIORITY?j:(next_+j)%list_.size();out.push_back(i);
            if(mode_==SPACE)break;
        }
        return out;
    }
    // The enumeration already expresses mode/tie preference. When more
    // than one observed cooling source exists, known remaining values are
    // necessary for earliest selection; unknown or hidden values aren't guesses.
    std::optional<std::size_t> chooseCooling(const std::vector<std::size_t>& v){
        std::optional<std::size_t> best;
        int bestTicks=INT_MAX,unknown=0,count=0;
        for(auto i:v){
            auto g=list_[i];auto* p=ptr(g);
            if(!p||p->ObservedCobReady()!=false||r().cobReserved(g))continue;
            ++count;
            if(auto ticks=p->ObservedCobCooldown();ticks&&*ticks>0){
                if(*ticks<bestTicks){best=i;bestTicks=*ticks;}
            }else{++unknown;if(count==1)best=i;}
        }
        if(count==1)return best;
        if(count>1&&unknown==0)return best;
        return std::nullopt;
    }
    int issue(int row,float col,bool recover){
        auto v=candidates();int target=aim(col);
        if(row<1||row>r().current->main.Rows())throw std::invalid_argument("invalid cannon target row");
        for(auto i:v)if(usable(list_[i])){
            remember(list_[i],r().emitCob(list_[i],row,target,false));
            if(mode_!=PRIORITY)next_=(i+1)%list_.size();
            return static_cast<int>(i);
        }
        if(!recover)return -1;
        auto selected=chooseCooling(v);
        if(!selected)return -1;
        auto i=*selected;remember(list_[i],r().emitCob(list_[i],row,target,true));
        if(mode_!=PRIORITY)next_=(i+1)%list_.size();
        return static_cast<int>(i);
    }
    static void requireRoof(){
        observed();
        if(r().current->main.Scene()!=4)throw std::logic_error("roof cannon operations need ordinary roof scene");
    }
    static int roofAdjusted(AGrid g){
        if(r().cobReserved(g))return -1;
        auto* p=ptr(g);
        int raw=AGetCobRecoverTime(p);
        return raw<0?raw:std::max(0,raw-RoofDelay);
    }
    std::optional<std::size_t> chooseRoof(bool recover){
        auto order=candidates();std::optional<std::size_t> best;
        int bestTicks=INT_MAX;
        bool unknown=false;
        for(auto i:order){
            auto g=list_[i];
            if(r().cobReserved(g)||!ptr(g))continue;
            int ticks=roofAdjusted(g);
            if(ticks<0){unknown=true;continue;}
            if(ticks==0)return i;
            if(recover&&ticks<bestTicks){best=i;bestTicks=ticks;}
        }
        return recover&&!unknown?best:std::nullopt;
    }
    int issueRoof(int row,float col,bool recover){
        requireRoof();int target=aim(col);
        if(row<1||row>r().current->main.Rows())throw std::invalid_argument("invalid roof target row");
        auto selected=chooseRoof(recover);
        if(!selected)return -1;
        auto i=*selected;
        remember(list_[i],r().emitRoofCob(list_[i],row,target,RoofDelay,recover));
        if(mode_!=PRIORITY)next_=(i+1)%list_.size();
        return static_cast<int>(i);
    }
    std::size_t find(AGrid g)const{auto i=std::find(list_.begin(),list_.end(),g);if(i==list_.end())throw std::invalid_argument("cannon not in list");return static_cast<std::size_t>(i-list_.begin());}
    void move(const std::vector<AGrid>& cells,bool top){
        if(mode_!=PRIORITY||auto_)throw std::logic_error("priority and materialized list required");
        std::set<AGrid> distinct;
        for(auto g:cells){find(g);if(!distinct.insert(g).second)throw std::invalid_argument("repeated priority cell");}
        std::erase_if(list_,[&](AGrid g){return distinct.count(g)!=0;});
        list_.insert(top?list_.begin():list_.end(),cells.begin(),cells.end());
    }
public:
    explicit ACobManager(SequentialMode mode=TIME):mode_(mode){}
    void SetList(const std::vector<AGrid>& cells){std::set<AGrid> ids;for(auto g:cells){check(g);if(!ids.insert(g).second)throw std::invalid_argument("duplicate cannon source");}list_=cells;next_=0;auto_=false;}
    void AutoSetList(){if(r().runningCallback){auto_=true;sync();}else{list_.clear();next_=0;auto_=true;}}
    void AutoGetList(){AutoSetList();}
    static constexpr int NO_EXIST_RECOVER_TIME=INT_MIN;
    static int GetRoofFlyTime(int cobCol,float dropCol){
        check({1,cobCol});(void)aim(dropCol);
        // Nominal empty-target stock NEXT timing; collision may be earlier.
        return RoofNominal;
    }
    int RoofFire(int row,float col){return issueRoof(row,col,false);}
    std::vector<int> RoofFire(const std::vector<APosition>& v){
        std::vector<int> out;for(auto p:v)out.push_back(RoofFire(p.row,p.col));return out;
    }
    int RecoverRoofFire(int row,float col){return issueRoof(row,col,true);}
    std::vector<int> RecoverRoofFire(const std::vector<APosition>& v){
        std::vector<int> out;for(auto p:v)out.push_back(RecoverRoofFire(p.row,p.col));return out;
    }
    static void RawRoofFire(int sr,int sc,int tr,float tc){
        requireRoof();AGrid g{sr,sc};check(g);
        if(roofAdjusted(g)!=0)throw std::logic_error("roof source not available by nominal fire deadline");
        r().emitRoofCob(g,tr,aim(tc),RoofDelay,false);
    }
    static void RawRoofFire(const std::vector<FireDrop>& v){
        for(auto x:v)RawRoofFire(x.cobRow,x.cobCol,x.dropRow,x.dropCol);
    }
    APlant* GetRoofUsablePtr(float col){
        requireRoof();(void)aim(col);
        auto i=chooseRoof(false);return i?ptr(list_[*i]):nullptr;
    }
    APlant* GetRoofRecoverPtr(float col){
        requireRoof();(void)aim(col);
        auto i=chooseRoof(true);return i?ptr(list_[*i]):nullptr;
    }
    std::vector<APlant*> GetRoofUsableList(float col){
        requireRoof();(void)aim(col);sync();
        std::vector<APlant*> out;for(auto g:list_)if(roofAdjusted(g)==0)out.push_back(ptr(g));return out;
    }
    std::vector<RecoverInfo> GetRoofRecoverList(float col){
        requireRoof();(void)aim(col);sync();
        std::vector<RecoverInfo> out;
        for(auto g:list_)out.push_back({r().cobReserved(g)?nullptr:ptr(g),roofAdjusted(g)});
        std::stable_sort(out.begin(),out.end(),[](const auto& a,const auto& b){return a.recoverTime<b.recoverTime;});
        return out;
    }
    static void Plant(int row,int col);
    void FixLatest();

    const std::vector<AGrid>& GetList(){if(auto_)sync();return list_;}
    const std::vector<AGrid>& GetList() const{if(auto_)throw std::logic_error("automatic cannon list not captured yet");return list_;}
    void SetSequentialMode(SequentialMode m){if(m!=TIME&&m!=SPACE&&m!=PRIORITY)throw std::invalid_argument("invalid cannon sequence mode");mode_=m;next_=0;}
    // 220630 changes the mode without rewinding the current sequence.
    void SetLegacyCycleMode(SequentialMode m){
        if(m!=TIME&&m!=SPACE)throw std::invalid_argument("invalid historical cannon mode");
        mode_=m;
    }
    void SetNext(int n){if(mode_==PRIORITY||auto_||n<1||static_cast<std::size_t>(n)>list_.size())throw std::invalid_argument("invalid next cannon");next_=static_cast<std::size_t>(n-1);}
    void SetNext(int row,int col){SetNext(static_cast<int>(find({row,col}))+1);}
    void Skip(int n){if(mode_==PRIORITY||auto_||list_.empty())throw std::logic_error("cyclic cannon list required");long long k=(static_cast<long long>(next_)+n)%static_cast<long long>(list_.size());if(k<0)k+=list_.size();next_=static_cast<std::size_t>(k);}
    void MoveToListTop(int row,int col){MoveToListTop({{row,col}});} void MoveToListTop(const std::vector<AGrid>& v){move(v,true);}
    void MoveToListBottom(int row,int col){MoveToListBottom({{row,col}});} void MoveToListBottom(const std::vector<AGrid>& v){move(v,false);}
    // AvZ1 TIME pao only: after a known refusal, retain the first earliest
    // unlocked source in cyclic order. No fire, reservation, wait or hidden state.
    struct LegacyRefusal { AGrid cell; int remaining; };
    std::optional<LegacyRefusal> TrackLegacyTimeRefusal(){
        if(mode_!=TIME)return std::nullopt;
        auto order=candidates();
        for(auto i:order){
            auto g=list_[i];auto* p=ptr(g);
            if(!r().cobReserved(g)&&(!p||!p->ObservedCobReady().has_value()))return std::nullopt;
        }
        auto best=chooseCooling(order);
        if(!best)return std::nullopt;
        auto cell=list_[*best];auto* plant=ptr(cell);
        auto cd=plant->ObservedCobCooldown();
        if(!cd||*cd<=0)return std::nullopt;
        next_=*best;
        return LegacyRefusal{cell,*cd};
    }
    int Fire(int row,float col){return issue(row,col,false);}
    std::vector<int> Fire(const std::vector<APosition>& v){std::vector<int> out;for(auto p:v)out.push_back(Fire(p.row,p.col));return out;}
    int RecoverFire(int row,float col){return issue(row,col,true);}
    std::vector<int> RecoverFire(const std::vector<APosition>& v){std::vector<int> out;for(auto p:v)out.push_back(RecoverFire(p.row,p.col));return out;}
    static void RawFire(int sr,int sc,int tr,float tc){
        observed();AGrid g{sr,sc};check(g);auto* p=ptr(g);
        if(!p||p->ObservedCobReady()!=true)throw std::logic_error("fresh visible ready cannon required");
        r().emitCob(g,tr,aim(tc),false);
    }
    static void RawFire(const std::vector<FireDrop>& v){for(auto x:v)RawFire(x.cobRow,x.cobCol,x.dropRow,x.dropCol);}
    APlant* GetUsablePtr(){
        for(auto i:candidates())if(usable(list_[i]))return ptr(list_[i]);
        return nullptr;
    }
    std::vector<APlant*> GetUsableList(){
        sync();std::vector<APlant*> out;
        for(auto g:list_)if(usable(g))out.push_back(ptr(g));
        return out;
    }
    APlant* GetRecoverPtr(){
        if(auto* p=GetUsablePtr())return p;
        auto best=chooseCooling(candidates());
        return best?ptr(list_[*best]):nullptr;
    }
    // The original lists ascending remaining time, stable for ties. Locally
    // queued sources are locked for this manager and never presented as ready.
    // Missing INT_MIN; projected remaining or 0; unknown/locked -1.
    std::vector<RecoverInfo> GetRecoverList(){
        sync();std::vector<RecoverInfo> out;
        for(auto g:list_){
            auto* p=ptr(g);
            if(r().cobReserved(g))out.push_back({nullptr,-1});
            else out.push_back({p,AGetCobRecoverTime(p)});
        }
        std::stable_sort(out.begin(),out.end(),[](const auto& lhs,const auto& rhs){return lhs.recoverTime<rhs.recoverTime;});
        return out;
    }

};
inline ACobManager aCobManager;
namespace AvZNext {
inline long long ScheduleRawFire(const ATime& t,int sr,int sc,int tr,float tc){
    if(!std::isfinite(tc)||tc<.5f||tc>9.5f)throw std::invalid_argument("invalid cannon target");
    Detail::r().requireFrame();auto* p=AvZNext::Detail::PublicPlantPtr(sr,sc,ACOB_CANNON);
    if(!p||!p->ObservedCobReady().has_value())throw std::logic_error("future action requires an observed visible cannon source");
    return Detail::r().emitCob({sr,sc},tr,Detail::CobAimColumn(tc),false,t);
}
}
