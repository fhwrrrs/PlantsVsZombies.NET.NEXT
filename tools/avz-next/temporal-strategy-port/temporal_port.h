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
inline std::size_t TemporalForecastRefusals=0;
inline std::vector<float> TemporalTryForecast(int identity,int horizon){
    TemporalRequireOriginalCoordinates();
    try{return AvZNext::EstimatePrivateGroundMotion(identity,horizon);}
    catch(const std::domain_error&){
        ++TemporalForecastRefusals;
        if(TemporalForecastRefusals<=8 || TemporalForecastRefusals%1024==0)
            std::fprintf(stderr,"NEXT Temporal conditional projection refused for native id %d (count=%zu); no safe placement inferred\n",identity,TemporalForecastRefusals);
        return {};
    }
}
// The SDK value is already normalized; an epoch/tick handle below protects
// retained cross-callback values rather than emulating native memory addresses.
using TemporalNativeZombie=AvZNext::PrivateZombieObservation;
inline std::vector<TemporalNativeZombie> TemporalPrivateZombies(){
    TemporalRequireOriginalCoordinates();
    auto values=AvZNext::PrivateCurrentZombieArray();
    if(std::any_of(values.begin(),values.end(),[](const auto& z){return !z.HasDetails();}))
        throw std::logic_error("native private zombie details unavailable");
    return values;
}
class TemporalZombieHandle {
    std::pair<long long,int> stamp_;
    TemporalNativeZombie value_;
public:
    explicit TemporalZombieHandle(const TemporalNativeZombie& z):stamp_(TemporalFrameStamp()),value_(z){}
    const TemporalNativeZombie* get()const{
        if(stamp_!=TemporalFrameStamp())throw std::logic_error("stale temporal zombie view");
        return &value_;
    }
    const TemporalNativeZombie* operator->()const{return get();}
};
