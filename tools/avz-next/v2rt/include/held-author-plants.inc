// Included only within AvZNext::Detail, only in the reviewed strict author profile.
// The two native collections are not the same allocator. Never synthesize a PC slot.
inline bool originalPlantSupportLayer(int type);
struct HeldPlants {
    long long epoch=-1,serial=-1;int tick=-1;unsigned long long revision=0;
    std::vector<APlant> values;
    std::map<std::pair<long long,int>,std::unique_ptr<APlant>> borrowed;
    std::set<int> previousIds,retired; // detect a recycled native identity rather than retarget a held reference.
    std::map<int,std::array<int,3>> provenShape;
};
inline HeldPlants& heldPlants(){static HeldPlants v;return v;}
inline const std::vector<APlant>& readAuthorPlants(){
    auto& r=AvZNext::Detail::r();r.requireFrame();auto& f=*r.current;
    if(!f.originalFullPlantView)throw std::logic_error("full authorized plant read required");
    auto& h=heldPlants();auto serial=r.issued?r.serial:0;
    if(h.epoch==f.epoch&&h.tick==f.tick&&h.serial==serial)return h.values;
    std::vector<APlant> next;std::set<int> ids;
    if(!r.issued){for(const auto& p:f.originalFullPlants){if(!ids.insert(p.Id()).second)throw std::logic_error("duplicate plant identity in full frame");next.push_back(p);}}
    else{
        if(!r.out||r.stop||r.issued>16)throw std::logic_error("held plant read exceeds action budget");
        *r.out<<"FRESH_PLANTS "<<f.epoch<<' '<<f.tick<<' '<<serial<<'\n'<<std::flush;
        auto line=[](size_t cap){std::string str;if(!std::getline(std::cin,str)||str.size()>cap)throw std::logic_error("missing/oversized plant record");return std::istringstream(str);};
        auto hs=line(128);std::string tag,extra;long long e,request;int t,num;
        if(!(hs>>tag>>e>>t>>request>>num)||hs>>extra||tag!="FRESH_PLANTS_RESULT"||e!=f.epoch||t!=f.tick||request!=serial||num<0||num>1024)throw std::logic_error("invalid/misaligned live plant header");
        for(int i=0;i<num;++i){
            auto ps=line(250);int id,kind,row,col,hp,sleep,maxHp,pos,x,y,def,left,top,width,height,state,cd;
            if(!(ps>>tag>>id>>kind>>row>>col>>hp>>sleep>>maxHp>>pos>>x>>y>>def>>left>>top>>width>>height>>state>>cd)||ps>>extra||
               tag!="FP"||id<0||!ids.insert(id).second||kind<0||kind>95||row<0||row>=f.main.Rows()||col<0||col>=9||hp<=0||
               (sleep!=0&&sleep!=1)||(maxHp!=-1&&maxHp<=0)||(pos!=0&&pos!=1)||(def!=0&&def!=1)||x< -4096||x>4096||y< -4096||y>4096||
               (!pos&&(x||y))||left< -4096||left>4096||top< -4096||top>4096||width<0||width>4096||height<0||height>4096||
               (!def&&(left||top||width||height))||(state!=-1&&(kind!=47||state<35||state>38))||cd< -1||(cd!=-1&&state==-1))
                throw std::logic_error("invalid held plant detail / duplicate identity");
            auto p=APlant(id,kind,row,col,hp,sleep!=0).WithPrivateStamp(e,t).WithOriginalLawnOffset(f.originalLawnOffset.value_or(0))
               .WithHpMax(maxHp==-1?std::nullopt:std::optional<int>(maxHp))
               .WithPosition(pos?std::optional(std::pair{x,y}):std::nullopt)
               .WithHorizontalDefense(def?std::optional(APlant::HorizontalDefense{left,width}):std::nullopt)
               .WithCobState(state==-1?std::nullopt:std::optional<int>(state)).WithCobStateCountdown(cd==-1?std::nullopt:std::optional<int>(cd));
            next.push_back(p);
        }
    }
    if(next.size()>1024)throw std::logic_error("plant count exceeds original array capacity");
    if(h.epoch!=f.epoch){h.previousIds.clear();h.retired.clear();h.provenShape.clear();}
    std::set<int> alive;
    for(const auto& p:next){
        auto [it,n]=h.provenShape.emplace(p.Id(),std::array<int,3>{p.Type(),p.Row(),p.Col()});
        if(h.retired.contains(p.Id())||(!n&&it->second!=std::array<int,3>{p.Type(),p.Row(),p.Col()}))
            throw std::logic_error("reused or reshaped native identity cannot revive prior plant borrow");
        alive.insert(p.Id());
    }
    if(h.provenShape.size()>16384)throw std::logic_error("plant identity evidence budget exhausted");
    for(int id:h.previousIds)if(!alive.contains(id))h.retired.insert(id);
    h.previousIds.swap(alive);
    h.values.swap(next);h.epoch=f.epoch;h.tick=f.tick;h.serial=serial;++h.revision;
    return h.values;
}
inline unsigned long long authorPlantGeneration(){(void)readAuthorPlants();return heldPlants().revision;}
inline const APlant& authorPlantValue(long long epoch,int id,int typ,int row,int col){
    auto& r=AvZNext::Detail::r();r.requireFrame();
    if(r.current->epoch!=epoch)throw std::logic_error("expired original plant borrow epoch");
    for(const auto& p:readAuthorPlants())if(p.Id()==id){
        if(p.Type()!=typ||p.Row()!=row||p.Col()!=col)throw std::logic_error("original live plant identity changed class/location");
        return p;
    }
    throw std::logic_error("borrowed original plant no longer alive; cannot target replacement");
}
inline APlant* authorPlantProxy(int id){
    const auto& rows=readAuthorPlants();auto& h=heldPlants();const auto key=std::pair{h.epoch,id};
    for(const auto& p:rows)if(p.Id()==id){
        if(auto old=h.borrowed.find(key);old!=h.borrowed.end()){(void)old->second->Hp();return old->second.get();}
        if(h.borrowed.size()>=16384)throw std::logic_error("bounded identity borrow lifetime exhausted");
        auto owner=std::make_unique<APlant>(p.AsAuthorIdentity(h.epoch));auto ret=owner.get();h.borrowed.emplace(key,std::move(owner));return ret;
    }
    throw std::logic_error("plant borrow not live");
}

// A separately negotiated native-origin/event-proof profile may supply PC-allocator slots.
// This wire has no effect on the game and cannot be enabled by a script/global setting.
// The ordinary release does NOT emit it: absent proof fails closed.
inline const std::map<int,int>& authorSlotNumbers(){
#ifndef PVZ_NEXT_STRICT_AUTHOR_SLOT_PROVENANCE
    throw std::logic_error("absolute 1051 slot unavailable: NEXT List has no original holes/free chain");
#else
    auto& r=AvZNext::Detail::r();r.requireFrame();auto& f=*r.current;
    const auto& source=readAuthorPlants();auto stamp=authorPlantGeneration();
    struct Evidence{unsigned long long revision=0;std::map<int,int> idSlots;};static Evidence evidence;
    if(stamp==evidence.revision)return evidence.idSlots;
    const long long serial=r.issued?r.serial:0;
    if(!r.out||r.stop)throw std::logic_error("no authority for original slot ledger");
    *r.out<<"FRESH_PLANT_SLOTS "<<f.epoch<<' '<<f.tick<<' '<<serial<<'\n'<<std::flush;
    auto line=[](size_t cap){std::string s;if(!std::getline(std::cin,s)||s.size()>cap)throw std::logic_error("missing/oversized original slot evidence");return std::istringstream(s);};
    auto h=line(128);std::string tag,more;long long epoch,request;int tick,n;
    if(!(h>>tag>>epoch>>tick>>request>>n)||h>>more||tag!="FRESH_PLANT_SLOTS_RESULT"||epoch!=f.epoch||tick!=f.tick||request!=serial||n<0||n>1024||static_cast<size_t>(n)!=source.size())throw std::logic_error("invalid slot evidence envelope");
    std::set<int> ids,slots;for(auto& p:source)ids.insert(p.Id());std::map<int,int> proven;
    for(int i=0;i<n;++i){int id,slot;auto row=line(64);
        if(!(row>>tag>>id>>slot)||row>>more||tag!="FSL"||slot<0||slot>=1024||!ids.erase(id)||!slots.insert(slot).second)throw std::logic_error("invalid/duplicate/missing slot evidence");
        proven.emplace(id,slot);}
    if(!ids.empty())throw std::logic_error("incomplete original slot identity census");
    evidence.idSlots=std::move(proven);evidence.revision=stamp;return evidence.idSlots;
#endif
}
inline int requireOriginalArraySlot(int id){return authorSlotNumbers().at(id);}
struct AuthorPlantQuery {int sign,id;};
inline AuthorPlantQuery authorFindPlant(int row,int col,int type,bool batch=false){
    auto& r=AvZNext::Detail::r();r.requireFrame();
    if(row<1||col<1||col>9||row>r.current->main.Rows()||type< -1||type>95)throw std::out_of_range("original plant query parameter");
    std::vector<AuthorPlantQuery> candidates;
    for(const auto& p:readAuthorPlants()){
        if(p.Row()!=row-1||p.Col()!=col-1)continue;
        const bool same=p.Type()==type||(!batch&&type==-1&&!originalPlantSupportLayer(p.Type()));
        const bool mismatch=!originalPlantSupportLayer(type)&&!originalPlantSupportLayer(p.Type());
        if(!same&&!mismatch)continue;
        const int newStatus=same?0:-2;
        candidates.push_back({newStatus,p.Id()});
    }
    if(candidates.empty())return {-1,-1};
    if(candidates.size()==1)return candidates[0];
    if(std::all_of(candidates.begin(),candidates.end(),[](auto a){return a.sign==-2;}))return {-2,-1};
    const auto& slots=authorSlotNumbers();
    const auto bySlot=[&](const auto& a,const auto& b){return slots.at(a.id)<slots.at(b.id);};
    const auto bound=std::minmax_element(candidates.begin(),candidates.end(),bySlot);
    return batch?*bound.second:*bound.first;
}
inline std::vector<APlant*> authorPlantIteration(){
    const auto& rows=readAuthorPlants();
    std::vector<int> ids;for(const auto& p:rows)ids.push_back(p.Id());
    if(ids.size()>1){const auto& slots=authorSlotNumbers();std::sort(ids.begin(),ids.end(),[&](int a,int b){return slots.at(a)<slots.at(b);});}
    std::vector<APlant*> values;for(int id:ids)values.push_back(authorPlantProxy(id));return values;
}
