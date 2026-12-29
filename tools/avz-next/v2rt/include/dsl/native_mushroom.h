#pragma once
// Explicit migration of the original mushroom DSL timing contract. This
// schedules real ordinary cards and exact identity-bound coffee; it never
// writes animation timers or plant activation state.
namespace AvZNext::Dsl {
inline void requireNaturalMushroomPort(){
#ifndef PVZ_NEXT_NATIVE_MUSHROOM_TIMING
    throw std::logic_error("I/N require explicit PVZ_NEXT_NATIVE_MUSHROOM_TIMING: ordinary timing, not forced activation");
#endif
}
inline bool mushroomDay(){
    const int scene=AGetMainObject()->Scene();
    if(scene<0||scene>5)throw std::logic_error("unsupported mushroom scene");
    return scene==0||scene==2||scene==4;
}
inline void mushroomLater(int delay,std::function<void()> fn){
    if(delay<0)throw std::invalid_argument("mushroom schedule is already missed");
    if(!delay){fn();return;}
    AConnect(ANowDelayTime(delay),std::move(fn));
}
inline AGrid selectMushroomCell(int type,const std::vector<AGrid>& options){
    if(!Detail::maintenanceCard(type))throw std::runtime_error("mushroom card absent, cooling or unaffordable");
    for(auto g:options)if(Detail::maintenanceVisibleLegal(type>=AM_PEASHOOTER?type-AM_PEASHOOTER:type,g))return g;
    throw std::runtime_error("no visible currently legal mushroom candidate; no forced planting");
}
inline void requireMushroomAck(long long rid){
    auto* ack=AvZNext::Ack(rid);
    if(!ack||ack->result!="planted")throw std::runtime_error("native mushroom/coffee action was not confirmed");
}
inline void wakeMushroom(AGrid grid,int type){
    auto* p=AvZNext::Detail::PublicPlantPtr(grid.row,grid.col,type);
    if(!p||!p->IsSleeping())throw std::runtime_error("expected dormant mushroom identity unavailable");
    if(!Detail::maintenanceCard(ACOFFEE_BEAN)||!Detail::maintenanceVisibleLegal(ACOFFEE_BEAN,grid))
        throw std::runtime_error("coffee packet not ready/affordable or target not legal");
    auto rid=Detail::r().emitCoffee(grid,type,p->Id());
    mushroomLater(1,[rid]{requireMushroomAck(rid);});
}
inline void normalMushroom(int type,const std::vector<AGrid>& cells,bool day){
    auto g=selectMushroomCell(type,cells);
    if(day&&!Detail::maintenanceCard(ACOFFEE_BEAN))throw std::runtime_error("day mushroom needs ready coffee packet");
    ACard(static_cast<APlantType>(type),g.row,g.col);
    auto rid=AvZNext::LastRequestId();
    mushroomLater(1,[=]{requireMushroomAck(rid);if(day)wakeMushroom(g,type);});
}
inline void imitatorMushroom(int type,const std::vector<AGrid>& cells,bool day){
    const int imitator=AM_PEASHOOTER+type;
    if(!Detail::maintenanceCard(imitator)){
        mushroomLater(day?319:320,[=]{normalMushroom(type,cells,day);});return;
    }
    auto g=selectMushroomCell(imitator,cells);
    if(day&&!AGetSeedPtr(ACOFFEE_BEAN))throw std::runtime_error("day imitator requires selected ordinary coffee card");
    ACard(static_cast<APlantType>(imitator),g.row,g.col);const auto rid=AvZNext::LastRequestId();
    mushroomLater(1,[rid]{requireMushroomAck(rid);});
    if(day){
        // Ordinary identity may not yet have appeared. Require observed
        // readiness at the nominal deadline; never accelerate morph.
        mushroomLater(320,[=]{wakeMushroom(g,type);});
    }
}
inline ATimeline mushroomTimeline(int type,const std::vector<APosition>& positions,bool tryImitator){
    requireNaturalMushroomPort();
    const auto candidates=Detail::maintenanceList(Detail::cardGridList(positions));
    if(candidates.empty())throw std::invalid_argument("empty mushroom target list");
    return ATimeline([=]{
        bool day=mushroomDay();
        // The actual in-engine DoSpecial occurs one tick before its next
        // visible death/effect observation; preserve the requested effect tick.
        const int shift=day?0:(tryImitator?199:200);
        mushroomLater(shift,[=]{if(tryImitator)imitatorMushroom(type,candidates,day);else normalMushroom(type,candidates,day);});
    },tryImitator?-618:-299);
}
}
inline ATimeline I(int row,float col,bool tryImitator=true){
    return AvZNext::Dsl::mushroomTimeline(AICE_SHROOM,{{row,col}},tryImitator);
}
inline ATimeline N(int row,float col,bool tryImitator=false){
    return AvZNext::Dsl::mushroomTimeline(ADOOM_SHROOM,{{row,col}},tryImitator);
}
inline ATimeline N(const std::vector<APosition>& positions,bool tryImitator=false){
    return AvZNext::Dsl::mushroomTimeline(ADOOM_SHROOM,positions,tryImitator);
}
inline ATimeline I(AIceFiller& filler=aIceFiller){
    AvZNext::Dsl::requireNaturalMushroomPort();
    return ATimeline([&filler,alive=filler.Lifetime()]{
        if(alive.expired())throw std::logic_error("ice filler owner no longer alive");
        if(!AvZNext::Dsl::mushroomDay())throw std::logic_error("stored ice coffee unavailable in nighttime");
        filler.Coffee();auto st=filler.Status();
        if(st.phase!="coffee-pending")throw std::runtime_error("no ordinary dormant ice ready for coffee");
        AvZNext::Dsl::mushroomLater(1,[rid=st.request]{AvZNext::Dsl::requireMushroomAck(rid);});
    },-298);
}
