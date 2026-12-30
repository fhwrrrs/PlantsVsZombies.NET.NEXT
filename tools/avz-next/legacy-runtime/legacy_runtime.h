#pragma once
// Independent adapter prototype for an explicitly selected AvZ1 source migration.
// Not an original AvZ binary ABI. Calls use actual v2 runtime operations.
// Private exact roster, registered key/mouse edges, and battle close cancellation require explicit matching native profiles.
#include "avz.h"
#include <climits>
#include <cmath>
#include <functional>
#include <optional>
#include <memory>
#include <stdexcept>
#include <string_view>
#include <set>
#include <utility>
#include <vector>

#ifdef PVZNEXT_LEGACY_SCOPED_QUEUE_PORT
#include "legacy_scoped_queue_detail.h"
#endif

namespace AvZ {
using Grid=AGrid;
using Position=APosition;
using PlantType=APlantType;
inline constexpr auto ICE_SHROOM=AICE_SHROOM,M_ICE_SHROOM=AM_ICE_SHROOM,
    COFFEE_BEAN=ACOFFEE_BEAN,WALL_NUT=AWALL_NUT,PUMPKIN=APUMPKIN,SQUASH=ASQUASH,
    PUFF_SHROOM=APUFF_SHROOM,SUN_SHROOM=ASUN_SHROOM,SCAREDY_SHROOM=ASCAREDY_SHROOM,
    FLOWER_POT=AFLOWER_POT,LILY_PAD=ALILY_PAD,DOOM_SHROOM=ADOOM_SHROOM,
    CHERRY_BOMB=ACHERRY_BOMB,BLOVER=ABLOVER,JALAPENO=AJALAPENO,KERNEL_PULT=AKERNEL_PULT,
    COB_CANNON=ACOB_CANNON,TALL_NUT=ATALL_NUT,SUNFLOWER=ASUNFLOWER;
inline constexpr auto NGT_30=APUMPKIN,YMJNP_47=ACOB_CANNON;
inline constexpr int PJ_0=0,CG_3=3,TT_4=4,WW_8=8,QS_11=11,BC_12=12,HT_14=14,
    XC_15=15,QQ_16=16,KG_17=17,TT_18=18,BJ_20=20,FT_21=21,TL_22=22,BY_23=23,HY_32=32;
namespace Port {
#ifdef PVZNEXT_LEGACY_SCOPED_QUEUE_PORT
using ScopedQueue::cursor;
#else
inline std::optional<ATime> cursor;
#endif
inline std::size_t cannonRefusals=0;
inline void recordCobResult(int result,const char* operation){
    if(result>=0)return;
    ++cannonRefusals;
    std::fprintf(stderr,"NEXT legacy %s refused: no observed legal cannon; no request sent\n",operation);
}
inline void recordCobResult(const std::vector<int>& results,const char* operation){
    for(int result:results)recordCobResult(result,operation);
}
inline bool live(){return AvZNext::Detail::r().runningCallback;}
inline void registration(){if(AvZNext::Detail::r().started||live())throw std::logic_error("legacy registration cursor cannot mutate in live callbacks");}
template<class Fn>void dispatch(Fn&& fn){
#ifdef PVZNEXT_LEGACY_SCOPED_QUEUE_PORT
    // Type erasure is owned by the queue; existing legacy actions use value
    // captures, never a dangling view of the native game.
    ScopedQueue::submit(AOperation(std::forward<Fn>(fn)));
#else
    if(live()){std::invoke(std::forward<Fn>(fn));return;}
    registration();if(!cursor)throw std::logic_error("explicit SetTime required before legacy timed operation");
    AConnect(*cursor,std::forward<Fn>(fn));
#endif
}
inline int plantColumn(float col){
    if(!std::isfinite(col)||col<.5f||col>=9.5f)throw std::invalid_argument("legacy planting column outside grid");
    return static_cast<int>(col+.5f);
}
inline float target(double col){
    if(!std::isfinite(col)||col<.5||col>9.5)throw std::invalid_argument("invalid legacy target column");
    return static_cast<float>(col);
}
}
#ifdef PVZNEXT_LEGACY_SCOPED_QUEUE_PORT
struct TimeWave{int time;int wave;};
inline void SetTime(int t,int w){Port::ScopedQueue::set(t,w);}
inline void SetTime(TimeWave t){SetTime(t.time,t.wave);}
inline int NowTime(int wave){return Port::ScopedQueue::now(wave);}
inline void SetNowTime(){
    Port::ScopedQueue::runtime().requireFrame();
    const auto t=ANowTime(true);
    if(t.time==INT_MIN)throw std::logic_error("legacy SetNowTime requires observed wave time");
    SetTime(t.time,t.wave);
}
class InsertGuard {
    bool previous_=Port::ScopedQueue::inserted;
public:
    explicit InsertGuard(bool insert){
        Port::ScopedQueue::requireHooks();
        if(!insert&&!Port::live())throw std::logic_error("direct legacy queue scope requires active frame");
        Port::ScopedQueue::inserted=insert;
    }
    InsertGuard(const InsertGuard&)=delete;
    InsertGuard& operator=(const InsertGuard&)=delete;
    ~InsertGuard(){Port::ScopedQueue::inserted=previous_;}
};
template<class F>void InsertOperation(F&& fn,const std::string& = "unknown"){
    Port::dispatch(std::forward<F>(fn));
}
template<class F>void InsertTimeOperation(int time,int wave,F&& fn,const std::string& desc="unknown"){
    SetTime(time,wave);InsertOperation(std::forward<F>(fn),desc);
}
template<class F>void InsertTimeOperation(TimeWave t,F&& fn,const std::string& desc="unknown"){
    InsertTimeOperation(t.time,t.wave,std::forward<F>(fn),desc);
}
#else
inline void SetTime(int t,int w){Port::registration();if(w<1||w>20||t<-1800||t>30000)throw std::invalid_argument("unsupported legacy wave time");Port::cursor=ATime(w,t);}
#endif
inline void SetTime(int t){if(!Port::cursor)throw std::logic_error("legacy SetTime requires first explicit wave");SetTime(t,Port::cursor->wave);}
inline void Delay(int delta){
#ifndef PVZNEXT_LEGACY_SCOPED_QUEUE_PORT
    Port::registration();
#endif
    if(!Port::cursor)throw std::logic_error("legacy Delay requires SetTime");
#ifdef PVZNEXT_LEGACY_SCOPED_QUEUE_PORT
    if(Port::cursor->time==Port::ScopedQueue::unknownTime)throw std::logic_error("legacy Delay requires non-sentinel SetTime");
#endif
    long long t=static_cast<long long>(Port::cursor->time)+delta;if(t<INT_MIN||t>INT_MAX)throw std::overflow_error("legacy Delay overflow");SetTime(static_cast<int>(t));
}
inline void SelectCards(const std::vector<int>& types){Port::registration();ASelectCards(types);}
inline PlantType LegacyName(std::string_view name){
    // Only the factual spellings needed by reviewed 200710 samples.
    if(name=="hbg")return AICE_SHROOM;
    if(name=="Mhbg")return AM_ICE_SHROOM;
    if(name=="kfd")return ACOFFEE_BEAN;
    if(name=="hmg")return ADOOM_SHROOM;
    if(name=="hy")return ALILY_PAD;
    if(name=="wg")return ASQUASH;
    if(name=="ytzd")return ACHERRY_BOMB;
    if(name=="syc")return ABLOVER;
    if(name=="ngt")return APUMPKIN;
    if(name=="xpg")return APUFF_SHROOM;
    throw std::invalid_argument("unreviewed historical card name");
}
inline std::set<int> legacyNamedDeck;
inline void SelectCards(const std::vector<std::string>& names){
    Port::registration();std::vector<int> types;
    for(const auto& name:names)types.push_back(LegacyName(name));
    ASelectCards(types);
    legacyNamedDeck=std::set<int>(types.begin(),types.end());
}
inline bool RangeIn(int value,const std::vector<int>& list){return ARangeIn(value,list);}
inline void SetZombies(const std::vector<int>& types){
    Port::registration();
#ifdef PVZNEXT_LEGACY_EXACT_ROSTER_PORT
    // Explicit isolated private scenario. The converter binds the actual
    // historical roster variant to the original source SHA.
#ifndef PVZNEXT_LEGACY_PRESERVE_FLAG_BUNGEES
#error "historical roster variant must be selected from verified source"
#endif
    static_assert(PVZNEXT_LEGACY_PRESERVE_FLAG_BUNGEES==0||PVZNEXT_LEGACY_PRESERVE_FLAG_BUNGEES==1);
    AvZNext::DeclarePrivateScopedMods(0);
    AvZNext::DeclarePrivateExactBase(types,PVZNEXT_LEGACY_PRESERVE_FLAG_BUNGEES==1);
#else
    // Only an explicitly authorized natural port may select this alternative.
    // Default SDK fails closed. Natural roster is not the prescribed original.
    ASetZombies(types,ASetZombieMode::AVERAGE);
#endif
}
#if defined(PVZNEXT_LEGACY_EXACT_ROSTER_PORT)||defined(PVZNEXT_LEGACY_LIVE_EXACT_ROSTER_PORT)
inline void SetWaveZombies(int wave,const std::vector<int>& types){
    Port::registration();
#ifdef PVZNEXT_LEGACY_LIVE_EXACT_ROSTER_PORT
    AvZNext::DeclareLiveExactWave(wave,types);
#else
    AvZNext::DeclarePrivateExactWave(wave,types);
#endif
}
#endif
inline void SetWavelength(const std::vector<ATime>& times){
    Port::registration();
    for(const auto& t:times)if(t.wave<1||t.wave>20||t.wave==9||t.wave==19||t.wave==20||t.time<601||t.time>2510)
        throw std::invalid_argument("outside historical AvZ1 wavelength bounds");
    ASetWavelength(times);
}
inline void StartMaidCheats(){Port::registration();AMaidCheats::Dancing();}
inline void Card(PlantType type,int row,float col){int grid=Port::plantColumn(col);Port::dispatch([=]{ACard(type,row,static_cast<float>(grid));});}
inline void Card(int slot,int row,float col){int grid=Port::plantColumn(col);Port::dispatch([=]{ACard(slot,row,static_cast<float>(grid));});}
inline void Card(const std::vector<ACardName>& cards){auto mapped=cards;for(auto& c:mapped)c.col=static_cast<float>(Port::plantColumn(c.col));Port::dispatch([mapped]{ACard(mapped);});}
inline std::vector<Grid> cardCells(const std::vector<Position>& cells){std::vector<Grid> grids;for(auto c:cells)grids.push_back({c.row,Port::plantColumn(c.col)});return grids;}
inline void Card(PlantType type,const std::vector<Position>& cells){auto grids=cardCells(cells);Port::dispatch([=]{ACard(type,grids);});}
inline void Card(int slot,const std::vector<Position>& cells){auto grids=cardCells(cells);Port::dispatch([=]{ACard(slot,grids);});}
struct NamedLegacyCard{std::string name;int row;float col;};
inline PlantType DeckLegacyName(std::string_view name){
    auto type=LegacyName(name);
    if(!legacyNamedDeck.contains(type))throw std::logic_error("legacy string card not in declared deck");
    return type;
}
inline void Card(std::string_view name,int row,float col){Card(DeckLegacyName(name),row,col);}
inline void Card(const std::vector<NamedLegacyCard>& names){
    std::vector<ACardName> mapped;for(const auto& c:names)mapped.push_back({DeckLegacyName(c.name),c.row,c.col});
    Card(mapped);
}
inline void Shovel(int row,int col,bool pumpkin=false){Port::dispatch([=]{AShovel(row,col,pumpkin);});}
inline void Ice3(int delay){Port::dispatch([delay]{AIce3(delay);});}
class PaoOperator{
    std::shared_ptr<ACobManager> manager_=std::make_shared<ACobManager>();
public:
    PaoOperator()=default;
private:
    static void fireOrdinary(ACobManager& manager,int row,float col){
        if(manager.Fire(row,col)>=0)return;
        if(auto info=manager.TrackLegacyTimeRefusal()){
            ++Port::cannonRefusals;
            std::fprintf(stderr,"NEXT legacy pao refused: target row %d, nearest R%dC%d needs %dcs; no request sent\n",
                row,info->cell.row,info->cell.col,info->remaining);
        }else{Port::recordCobResult(-1,"pao");}
    }
public:
    PaoOperator(const PaoOperator&)=delete;
    PaoOperator& operator=(const PaoOperator&)=delete;
    // Callback captures retain the specific manager instance without borrowing this.
    void resetPaoList(const std::vector<Grid>& cells){Port::dispatch([manager=manager_,cells]{manager->SetList(cells);});}
    void autoGetPaoList(){Port::dispatch([manager=manager_]{manager->AutoGetList();});}
    void pao(int r,double c){float x=Port::target(c);Port::dispatch([manager=manager_,r,x]{fireOrdinary(*manager,r,x);});}
    void pao(const std::vector<Position>& cells){Port::dispatch([manager=manager_,cells]{for(auto cell:cells)fireOrdinary(*manager,cell.row,cell.col);});}
    void recoverPao(int r,double c){float x=Port::target(c);Port::dispatch([manager=manager_,r,x]{Port::recordCobResult(manager->RecoverFire(r,x),"recoverPao");});}
    void recoverPao(const std::vector<Position>& cells){Port::dispatch([manager=manager_,cells]{Port::recordCobResult(manager->RecoverFire(cells),"recoverPao");});}
    void roofPao(int r,double c){float x=Port::target(c);Port::dispatch([manager=manager_,r,x]{Port::recordCobResult(manager->RoofFire(r,x),"roofPao");});}
    void roofPao(const std::vector<Position>& cells){Port::dispatch([manager=manager_,cells]{Port::recordCobResult(manager->RoofFire(cells),"roofPao");});}
    void fixLatestPao(){Port::dispatch([manager=manager_]{manager->FixLatest();});}
};
inline PaoOperator pao_operator;
inline std::size_t LegacyCannonRefusals() noexcept{return Port::cannonRefusals;}
class IceFiller{
    std::shared_ptr<AIceFiller> filler_=std::make_shared<AIceFiller>();
public:
    void start(const std::vector<Grid>& cells){
        if(!Port::cursor){Port::registration();filler_->Start(cells);}
        else Port::dispatch([filler=filler_,cells]{filler->Start(cells);});
    }
    void coffee(){Port::dispatch([filler=filler_]{filler->Coffee();});}
    void pause(){Port::dispatch([filler=filler_]{filler->Pause();});}
};
inline IceFiller ice_filler;
class PlantFixer{
    std::shared_ptr<APlantFixer> fixer_=std::make_shared<APlantFixer>();
public:
    void start(int type,const std::vector<Grid>& cells={},int hp=150){Port::dispatch([fixer=fixer_,type,cells,hp]{fixer->Start(type,cells,hp);});}
    void resetFixHp(int hp){Port::dispatch([fixer=fixer_,hp]{fixer->SetHp(hp);});}
};
inline PlantFixer plant_fixer;
// Scoped to the registered native key event only. No cursor fallback or global mouse reading.
inline int MouseRow(){return AMouseRow();}
inline float MouseCol(){return AMouseCol();}
template<class F>void KeyConnect(char key,F&& callback){Port::registration();AConnect(key,std::forward<F>(callback));}
// Optional reviewed *in-fight* close-key port; original menu close signal is not supported.
#ifdef PVZNEXT_LEGACY_FIGHT_CLOSE_PORT
enum EffectiveMode{MAIN_UI=0,MAIN_UI_OR_FIGHT_UI=1};
inline void OpenMultipleEffective(char close='C',int mode=MAIN_UI){
    Port::registration();
    if(mode!=MAIN_UI&&mode!=MAIN_UI_OR_FIGHT_UI)throw std::invalid_argument("unknown legacy repeat mode");
    ASetReloadMode(mode==MAIN_UI?AReloadMode::MAIN_UI:AReloadMode::MAIN_UI_OR_FIGHT_UI);
    ASetReloadCancelKey(close);
}
#endif
// Private exact roster adapter is deliberately opt-in; default remains unsupported.


}
