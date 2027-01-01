#pragma once
#include "avz.h"
#include <cstdlib>
#include <array>
#include <algorithm>
#include <memory>
#include <optional>
#ifdef TEST
#error "Original TEST save-overwrite/SL mode is not supported by this reviewed private strategy port"
#endif
// A real observed native event, not an OS-global key state.
inline bool TemporalBoardEdge(char c){
    auto& r=AvZNext::Detail::r();r.requireFrame();
    if(!r.current->boardKeysAvailable)throw std::logic_error("explicit native board keys required");
    return r.current->boardKeys.contains(static_cast<unsigned char>(c));
}
inline void TemporalRequireConsent(){
    auto* v=std::getenv("PVZ_TEMPORAL_PRIVATE_PORT");
    if(!v||std::string_view(v)!="1")throw std::logic_error("explicit reviewed private-strategy migration required; original modal/TEST semantics absent");
    (void)AvZNext::PrivateStartupRound();
}
inline void TemporalDeclareScope(){
    // Explicit isolated fog-removal scenario, not generic hidden-information access.
    AvZNext::DeclarePrivateScopedMods(2);
    std::fputs("NEXT Temporal private port: native scoped RemoveFog; original AccelerateGame and SetImprovePerformance are not implemented or equivalent.\n",stderr);
}
inline void TemporalKeyController(float speed){
    static constexpr std::array<float,7> gears={.1f,.25f,.5f,1.f,2.5f,5.f,10.f};
    auto current=std::make_shared<float>(speed);ASetGameSpeed(*current);
    AConnect('A',[current]{auto it=std::lower_bound(gears.begin(),gears.end(),*current);if(it!=gears.begin()){*current=*std::prev(it);ASetGameSpeed(*current);}});
    AConnect('D',[current]{auto it=std::upper_bound(gears.begin(),gears.end(),*current);if(it!=gears.end()){*current=*it;ASetGameSpeed(*current);}});
    AConnect('S',[current]{*current=1.f;ASetGameSpeed(*current);});
    // Immediate explicitly negotiated close only; original deferred UI choice absent.
    ASetReloadCancelKey('Q');
}
// The SDK explicitly normalizes original lawn coordinates once. This mapper
// requires that profile and validates the original FE lattice without subtracting again.
inline std::pair<long long,int> TemporalFrameStamp(){
    auto& r=AvZNext::Detail::r();r.requireFrame();
    return {r.current->epoch,r.current->tick};
}
inline void TemporalRequireOriginalCoordinates(){
    if(!AvZNext::OriginalLawnCoordinatesActive())
        throw std::logic_error("Temporal requires explicit --original-lawn-coordinates");
    const auto stamp=TemporalFrameStamp();
    static std::optional<std::pair<long long,int>> validated;
    if(validated==stamp)return;
    auto m=AGetMainObject();
    if(m->Scene()!=3||m->Rows()!=6)throw std::logic_error("Temporal requires native six-row fog pool");
    for(int row=1;row<=6;++row)for(int col=1;col<=9;++col){
        auto cell=AGridToCoordinate(row,static_cast<float>(col));
        if(cell.first!=80*col||cell.second!=120+85*(row-1))
            throw std::logic_error("Temporal native board lattice differs from original FE coordinates");
    }
    validated=stamp;
}
// The SDK value is already normalized; an epoch/tick handle below protects
// retained cross-callback values rather than emulating native memory addresses.
using TemporalNativeZombie=AvZNext::PrivateZombieObservation;
#ifdef PVZ_NEXT_STRICT_AUTHOR_ZOMBIE_PROVENANCE
// Original alive iterator is ascending DataArray slot. NEXT List order alone is not proof.
inline void TemporalOrderZombies(std::vector<TemporalNativeZombie>& values){
    auto& r=AvZNext::Detail::r();r.requireFrame();auto& f=*r.current;
    struct Proof{long long epoch=-1,serial=-1;int tick=-1;std::map<int,int> slots;};
    static Proof proof;
    std::set<int> ids;for(const auto& z:values)if(!ids.insert(z.Id()).second)throw std::logic_error("duplicate current zombie identity");
    long long serial=r.issued?r.serial:0;
    if(proof.epoch!=f.epoch||proof.tick!=f.tick||proof.serial!=serial){
        if(!r.out||r.stop||values.size()>1024)throw std::logic_error("original zombie slot proof unavailable");
        *r.out<<"FRESH_ZOMBIE_SLOTS "<<f.epoch<<' '<<f.tick<<' '<<serial<<'\n'<<std::flush;
        auto rd=[](size_t cap){std::string v;if(!std::getline(std::cin,v)||v.size()>cap)throw std::logic_error("zombie slots missing or oversized");return std::istringstream(v);};
        auto header=rd(100);long long epoch,observedSerial;int tick,n;std::string tag,junk;
        if(!(header>>tag>>epoch>>tick>>observedSerial>>n)||header>>junk||tag!="FRESH_ZOMBIE_SLOTS_RESULT"||epoch!=f.epoch||tick!=f.tick||observedSerial!=serial||n<0||n>1024||static_cast<size_t>(n)!=values.size())throw std::logic_error("stale or incomplete zombie slot envelope");
        auto required=ids;std::set<int> used;std::map<int,int> numbers;
        for(int i=0;i<n;++i){auto row=rd(50);int id,slot;
            if(!(row>>tag>>id>>slot)||row>>junk||tag!="FZSL"||!required.erase(id)||slot<0||slot>=1024||!used.insert(slot).second)
                throw std::logic_error("duplicate or invalid original zombie slot");
            numbers.emplace(id,slot);}
        if(!required.empty())throw std::logic_error("missing native living zombie slot");
        proof.epoch=epoch;proof.tick=tick;proof.serial=observedSerial;proof.slots.swap(numbers);
    }
    if(ids.size()!=proof.slots.size()||std::any_of(ids.begin(),ids.end(),[&](int id){return !proof.slots.contains(id);}))
        throw std::logic_error("same-tick living zombie census changed without proof");
    std::sort(values.begin(),values.end(),[&](const auto& a,const auto& b){return proof.slots.at(a.Id())<proof.slots.at(b.Id());});
}
#endif
inline std::vector<TemporalNativeZombie> TemporalPrivateZombies(){
    TemporalRequireOriginalCoordinates();
    auto values=AvZNext::PrivateCurrentZombieArray();
    if(std::any_of(values.begin(),values.end(),[](const auto& z){return !z.HasDetails();}))
        throw std::logic_error("native private zombie details unavailable");
#ifdef PVZ_NEXT_STRICT_AUTHOR_ZOMBIE_PROVENANCE
    TemporalOrderZombies(values);
#endif
    return values;
}
class TemporalZombieHandle {
    std::pair<long long,int> stamp_;
    TemporalNativeZombie value_;
public:
    explicit TemporalZombieHandle(const TemporalNativeZombie& z):stamp_(TemporalFrameStamp()),value_(z){
        if(!z.HasDetails()||z.details->epoch!=stamp_.first||z.details->tick!=stamp_.second)
            throw std::logic_error("unbound temporal zombie observation");
    }
    const TemporalNativeZombie* get()const{
        auto& rt=AvZNext::Detail::r();rt.requireFrame();const auto& f=*rt.current;
        if(f.epoch!=stamp_.first||f.tick<stamp_.second||!f.originalLawnOffset||
            *f.originalLawnOffset!=value_.originalXOffset||!f.privateEntitiesAvailable)
            throw std::logic_error("stale temporal zombie epoch, time or coordinate profile");
        if(f.tick==stamp_.second)return &value_;
        // Preserve the author's chosen membership and timing; refresh only
        // fields of the same game identity when read in a later callback.
        // Never substitute another zombie, add members or run _Observe early.
        const TemporalNativeZombie* out=nullptr;
        for(const auto& current:f.privateZombies)if(current.Id()==value_.Id()){
            if(out||current.Type()!=value_.Type()||!current.HasDetails()||current.details->epoch!=f.epoch||
               current.details->tick!=f.tick||current.originalXOffset!=*f.originalLawnOffset)
                throw std::logic_error("ambiguous temporal zombie identity or stale observation");
            out=&current;
        }
        if(!out)throw std::logic_error("author zombie no longer in observed array; original slot reuse is not assumed");
        return out;
    }
    const TemporalNativeZombie* operator->()const{return get();}
};

#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
// Pinned TemporalShards source: single indices are only compared with zero.
// Do not expose a made-up nonnegative original slot for those comparisons.
struct TemporalAuthorPlantStatus {
    int sign;
    bool operator>=(int n)const{if(n!=0)throw std::logic_error("not a pure presence comparison");return sign>=0;}
    bool operator<(int n)const{if(n!=0)throw std::logic_error("not a pure presence comparison");return sign<0;}
};
inline TemporalAuthorPlantStatus TemporalAuthorPlantSign(int row,int col,int type=-1){
    return {AvZNext::Detail::authorFindPlant(row,col,type).sign};
}
inline std::vector<int> TemporalAuthorPlantSigns(const std::vector<AGrid>& cells,int type){
    std::vector<int> signs;for(const auto& g:cells)signs.push_back(AvZNext::Detail::authorFindPlant(g.row,g.col,type,true).sign);
    return signs; // Only feeds MergeVectors<int> and "if(idx<0)". Never indexes PlantArray.
}
#define AGetPlantIndex TemporalAuthorPlantSign
#define AGetPlantIndices TemporalAuthorPlantSigns
#endif

// Keep the original "#ifdef HEADER_MOD_EXIST" branch live even without a plugin.
// NEXT private observation is not evidence of rendered fog removal or original elapsed-speed behavior.
enum class TemporalScopedModRequest { accelerate, removeFog };
inline constexpr auto AccelerateGame=TemporalScopedModRequest::accelerate;
inline constexpr auto RemoveFog=TemporalScopedModRequest::removeFog;
inline void EnableModsScoped(TemporalScopedModRequest a,TemporalScopedModRequest b){
    if(a!=AccelerateGame||b!=RemoveFog)throw std::logic_error("undeclared original mod request");
#ifdef PVZ_NEXT_STRICT_AUTHOR_PERFORMANCE
    if(!AvZNext::Detail::authorImprovePerformanceIntent.has_value())
        throw std::logic_error("original AAsm::SetImprovePerformance startup intent missing");
    constexpr int fog=2,improve=8,accelerate=16;
    // Actual handshake must advertise the full requested engine feature set.
    // This is an intent declaration only, not a claim the native gate accepted it.
    AvZNext::DeclarePrivateScopedMods(fog|accelerate|(*AvZNext::Detail::authorImprovePerformanceIntent?improve:0));
#else
    throw std::logic_error("original AccelerateGame/RemoveFog pair is not a verified native equivalent; refusing before tactics");
#endif
}
