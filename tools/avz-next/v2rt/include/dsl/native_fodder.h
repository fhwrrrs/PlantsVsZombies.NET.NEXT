#pragma once
// Independent ordinary-card and identity-guarded shovel implementation of
// temporary fodder. Wave-origin conditions require the separate explicit
// native private entity profile. No original pointer or address manipulation.
namespace AvZNext::Dsl {
enum class FodderWave {Any,Current,Previous};
struct FodderWaveTag {FodderWave wave;};
struct FodderConstraint {
    std::optional<int> type;
    FodderWave wave=FodderWave::Any;
    FodderConstraint(AZombieType value):type(static_cast<int>(value)){}
    FodderConstraint(FodderWaveTag value):wave(value.wave){}
    bool matches(int kind,std::optional<int> origin,int current)const{
        if(type&&*type!=kind)return false;
        if(wave==FodderWave::Any)return true;
        if(!origin)throw std::logic_error("fodder wave criterion requires actual private native zombie origin");
        return wave==FodderWave::Current?*origin+1==current:*origin+1<current;
    }
};
inline FodderConstraint operator&(AZombieType type,FodderWaveTag wave){FodderConstraint c(type);c.wave=wave.wave;return c;}
inline FodderConstraint operator&(FodderWaveTag wave,AZombieType type){return type&wave;}
inline std::vector<APlantType> positiveFodderCards(std::vector<APlantType> cards){
    std::set<int> distinct;
    for(auto v:cards)if(v<0||v==AIMITATOR||v>88||!distinct.insert(v).second)throw std::invalid_argument("invalid or duplicate fodder seed");
    return cards;
}
inline std::vector<APlantType> currentFodderCards(){
    std::vector<std::pair<int,APlantType>> candidates;
    for(auto& seed:aAliveSeedFilter){
        int code=seed.CardType(),base=code>=49?code-49:code;
        if(code<0||base==ALILY_PAD||base==ACOFFEE_BEAN)continue;
        auto recharge=seed.ObservedBaseRecharge();if(!recharge)throw std::logic_error("automatic fodder needs actual selected seed definition recharge");
        if(*recharge!=750)continue;
        auto price=seed.ObservedCost();if(!price)throw std::logic_error("automatic fodder needs actual selected seed prices");
        candidates.emplace_back(*price,static_cast<APlantType>(code));
    }
    std::sort(candidates.begin(),candidates.end());
    std::vector<APlantType> result;for(auto [price,type]:candidates){static_cast<void>(price);result.push_back(type);}return result;
}
inline std::vector<APosition> unpackFodderPositions(const std::vector<APosition>& positions){
    std::vector<APosition> result;
    for(const auto& p:positions){
        if(!std::isfinite(p.col)||std::trunc(p.col)!=p.col||p.col<1||p.col>9)throw std::invalid_argument("fodder integral column required");
        for(int row:targetRows(p.row))result.emplace_back(row,p.col);
    }
    if(result.size()>24)throw std::length_error("fodder placement bound");
    return result;
}
inline std::set<int> triggeredFodderRows(const std::vector<FodderConstraint>& conditions){
    auto& rt=Detail::r();rt.requireFrame();std::set<int> rows;
    const int wave=ANowWave();
    if(rt.current->privateEntitiesAvailable){
        for(const auto& z:PrivateCurrentZombieArray())
            if(std::any_of(conditions.begin(),conditions.end(),[&](const auto& c){return c.matches(z.Type(),z.AtWave(),wave);}))rows.insert(z.Row()+1);
    }else{
        if(std::any_of(conditions.begin(),conditions.end(),[](const auto& c){return c.wave!=FodderWave::Any;}))
            throw std::logic_error("fodder birth-wave constraints need separately authorized private entity observation");
        for(auto& z:aAliveZombieFilter)
            if(std::any_of(conditions.begin(),conditions.end(),[&](const auto& c){return c.matches(z.Type(),std::nullopt,wave);}))rows.insert(z.Row()+1);
    }
    return rows;
}
struct FodderRequest {long long request;int row,col;};
inline void removeOwnedFodder(const std::vector<FodderRequest>& requests){
    auto& rt=Detail::r();rt.requireFrame();
    for(const auto& r:requests){
        const auto* ack=AvZNext::Ack(r.request);
        if(!ack)throw std::logic_error("fodder removal lacks terminal native placement ACK");
        if(ack->result!="planted")continue;
        if(!ack->plantIdentity){std::cerr<<"NEXT fodder removal skipped: no proven identity\n";continue;}
        for(const auto& p:rt.current->plants)if(p.Id()==*ack->plantIdentity&&p.Row()+1==r.row&&p.Col()+1==r.col&&p.Hp()>0){
            rt.emitPriorityShovel(r.row,r.col,p.Type(),p.Id());break;
        }
    }
}
inline void placeFodder(const std::vector<APlantType>& fixed,int delay,const std::vector<APosition>& locations,bool allLand,const std::vector<FodderConstraint>& conditions){
    auto& rt=Detail::r();rt.requireFrame();
    if(delay>30000||delay<0)throw std::invalid_argument("fodder removal delay bound");
    const auto cards=fixed.empty()?currentFodderCards():fixed;
    auto positions=locations;
    if(allLand){
        for(int r=1;r<=rt.current->main.Rows();r++){
            int scene=rt.current->main.Scene();
            if((scene==2||scene==3)&&(r==3||r==4))continue;
            positions.emplace_back(r,9.0f);
        }
    }
    if(!conditions.empty()){
        auto rows=triggeredFodderRows(conditions);
        std::erase_if(positions,[&](const auto& p){return !rows.contains(p.row);});
    }
    std::vector<FodderRequest> placed;
    auto next=cards.begin();
    for(const auto& p:positions){
        if(p.row<1||p.row>rt.current->main.Rows())throw std::invalid_argument("fodder row outside native board");
        while(next!=cards.end()&&!AIsSeedUsable(*next))++next;
        if(next==cards.end()){std::cerr<<"NEXT fodder stopped: no available selected seed for remaining cells\n";break;}
        if(delay>0){
            const auto id=RequestObservedCard(*next,p.row,p.col);
            placed.push_back({id,p.row,static_cast<int>(p.col)});
        }else ACard(*next,p.row,p.col);
        ++next;
    }
    if(delay>0&&!placed.empty())AConnect(ANowDelayTime(delay),[placed=std::move(placed)]{removeOwnedFodder(placed);});
}
}
inline constexpr AvZNext::Dsl::FodderWaveTag CURR_WAVE{AvZNext::Dsl::FodderWave::Current};
inline constexpr AvZNext::Dsl::FodderWaveTag PREV_WAVES{AvZNext::Dsl::FodderWave::Previous};
class AFodder {
    std::vector<APlantType> fixed_;
public:
    using Constraint=AvZNext::Dsl::FodderConstraint;
    AFodder()=default;
    explicit AFodder(std::vector<APlantType> types):fixed_(AvZNext::Dsl::positiveFodderCards(std::move(types))){}
    template<class... T> requires(sizeof...(T)>0&&(std::convertible_to<T,int>&&...))
    explicit AFodder(T... types):AFodder(std::vector<APlantType>{static_cast<APlantType>(types)...}){}
    void SetCards(const std::vector<APlantType>& types){fixed_=AvZNext::Dsl::positiveFodderCards(types);}
    int AvailableCount(int maxCd=0)const{
        int count=0;const auto cards=fixed_.empty()?AvZNext::Dsl::currentFodderCards():fixed_;
        for(auto t:cards)if(auto* seed=AGetSeedPtr(t);seed&&(seed->IsUsable()||(seed->RemainingCooldown()>0&&seed->RemainingCooldown()<=maxCd)))++count;
        return count;
    }
    class Trigger {
        std::vector<APlantType> fixed_;
        std::vector<Constraint> conditions_;
        ATimeline make(int delay,std::vector<APosition> locations,bool allLand)const{
            auto cards=fixed_;auto conditions=conditions_;
            auto positions=AvZNext::Dsl::unpackFodderPositions(locations);
            return ATimeline([cards=std::move(cards),conditions=std::move(conditions),positions=std::move(positions),delay,allLand]{
                AvZNext::Dsl::placeFodder(cards,delay,positions,allLand,conditions);
            });
        }
    public:
        Trigger(std::vector<APlantType> fixed,std::vector<Constraint> conditions):fixed_(std::move(fixed)),conditions_(std::move(conditions)){}
        ATimeline operator()(int delay,const std::vector<APosition>& positions)const{return make(delay,positions,false);}
        ATimeline operator()(int delay,APosition position)const{return make(delay,{position},false);}
        ATimeline operator()(int delay,int rows)const{return make(delay,{{rows,9.0f}},false);}
        ATimeline operator()(int delay)const{return make(delay,{},true);}
    };
    Trigger TriggerBy(const std::vector<Constraint>& conditions)const{return Trigger(fixed_,conditions);}
    template<class... T> requires(sizeof...(T)>0&&(std::convertible_to<T,Constraint>&&...))
    Trigger TriggerBy(T... cond)const{return Trigger(fixed_,std::vector<Constraint>{cond...});}
    ATimeline operator()(int delay,const std::vector<APosition>& positions)const{return Trigger(fixed_,{})(delay,positions);}
    ATimeline operator()(int delay,APosition position)const{return Trigger(fixed_,{})(delay,position);}
    ATimeline operator()(int delay,int rows)const{return Trigger(fixed_,{})(delay,rows);}
    ATimeline operator()(int delay)const{return Trigger(fixed_,{})(delay);}
};
inline AFodder C;
