// Phase5 late-ready ordinary AvZ2 SDK strategy for the final-wave slice
// of TemporalShards' FE formation, not a translation/execution of FE C++.
// It consumes only player-facing own plants, seed cooldown, sun, wave time and
// the declared test profile. The fog enemy filter is intentionally unavailable.
#include <avz.h>
#include <array>
#include <cassert>
#include <iostream>
#include <vector>

#ifndef QA_CLASS
#error Must explicitly choose the declared slow/variable/fast/top fixture
#endif
static_assert(QA_CLASS>=0&&QA_CLASS<=3);
namespace {
constexpr int slow=0,variable=1,fast=2,top=3;
constexpr std::array<AGrid,12> criticalShell={{{3,5},{4,5},{3,6},{4,6},{1,3},{6,3},{1,2},{6,2},{1,1},{2,1},{5,1},{6,1}}};
constexpr std::array<AGrid,4> tempShell={{{1,4},{2,4},{5,4},{6,4}}};
constexpr std::array<AGrid,8> fumes={{{1,4},{2,4},{5,4},{6,4},{1,5},{2,5},{5,5},{6,5}}};
constexpr std::array<AGrid,8> fillers={{{1,6},{6,6},{2,6},{5,6},{1,7},{6,7},{2,7},{5,7}}};
// A conservative finite-cell heuristic: no prediction, no hidden fog state.
constexpr std::array<AGrid,8> iceCells={{{1,7},{6,7},{2,7},{5,7},{1,8},{6,8},{2,8},{5,8}}};
constexpr std::array<AGrid,3> copyDoomCells={{{4,7},{3,7},{4,8}}};
constexpr std::array<AGrid,3> upperDoom={{{2,8},{2,7},{1,7}}};
constexpr std::array<AGrid,3> lowerDoom={{{5,8},{5,7},{6,7}}};
constexpr std::array<AGrid,3> upperAsh={{{1,8},{1,7},{1,9}}};
constexpr std::array<AGrid,3> lowerAsh={{{6,8},{6,7},{6,9}}};
std::array<std::array<int,54>,89> backoff{};
struct Pending {long long rid=0;APlantType seed=APEASHOOTER;AGrid grid{0,0};const char* purpose=nullptr;};
Pending request;
int now=0,lastWave=-1,relative=INT_MIN,issued=0,confirmed=0,rejected=0;
int nextBlover=1800;
bool iceDone=false,copyDone=false,jalaDone=false,doomDone=false,squashDone=false;
std::array<bool,2> spikeDone{};
AGrid copyPad{0,0};
int key(AGrid g){return (g.row-1)*9+g.col-1;}
const APlant* at(AGrid g,int type){return AGetPlantPtr(g.row,g.col,type);}
bool ownTopFree(AGrid g){
    for(auto& p:aAlivePlantFilter)if(p.Row()==g.row-1&&p.Col()==g.col-1&&p.Type()!=ALILY_PAD&&p.Type()!=APUMPKIN)return false;
    return true;
}
bool usable(APlantType seed,AGrid g){
    if(!AIsSeedUsable(seed)||backoff[static_cast<int>(seed)][key(g)]>now)return false;
    auto index=AGetSeedIndex(seed);
    if(index<0)return false;
    const auto card=AGetMainObject()->SeedArray()[index];
    // Actual engine active-bit and elapsed fields, not a speculative CD. A
    // seemingly clickable card whose authoritative cooldown is unavailable
    // is not assumed legal; explicit native placement receipt is still final.
    if(!card.HasCooldownFields()||!card.IsUsable())return false;
    // Known native grid cooldown/rejection may block an attempt. Neither
    // hidden nor unavailable data is recast as clean. In those cells this
    // independent player-like controller can attempt an ordinary placement
    // and accept its real rejection, exactly as a human click would.
    if(auto cell=AvZNext::PublicGridCooldown(g);cell&&cell->Remaining()>0)return false;
    int rejection=AAsm::GetPlantRejectType(static_cast<int>(seed)%AM_PEASHOOTER,g.row-1,g.col-1);
    return rejection==AAsm::NIL||rejection==AAsm::UNAVAILABLE;
}
bool issue(APlantType seed,AGrid g,const char* purpose){
    if(!usable(seed,g))return false;
    assert(!request.rid&&AvZNext::Pending()==0);
    ACard(seed,g.row,g.col); request={AvZNext::LastRequestId(),seed,g,purpose};
    assert(request.rid>0);++issued;
    std::cerr<<"FE-QA request "<<request.rid<<" tick="<<now<<" relative="<<relative<<" seed="<<seed<<" grid="<<g.row<<","<<g.col<<" purpose="<<purpose<<" sun="<<AGetMainObject()->Sun()<<'\n';
    return true;
}
template<std::size_t N>bool choose(APlantType seed,const std::array<AGrid,N>& cells,const char* purpose){
    for(auto g:cells)if(ownTopFree(g)&&issue(seed,g,purpose))return true;
    return false;
}
void resolve(const AvZNext::Receipt& a){
    std::string p=request.purpose;
    if(a.result=="planted"){
        ++confirmed;
        if(p=="ice")iceDone=true;
        if(p=="copy-doom")copyDone=true;
        if(p=="copy-pad")copyPad=request.grid;
        if(p=="late-jalapeno")jalaDone=true;
        if(p=="late-doom")doomDone=true;
        if(p=="late-squash")squashDone=true;
        if(p=="spike")spikeDone[request.grid.row==1?0:1]=true;
        if(p=="blover")nextBlover=relative+1300;
    }else{
        ++rejected;
        // Native failure means re-observe. Never overwrite/force this cell;
        // bound retry frequency to avoid flooding ordinary game input.
        backoff[static_cast<int>(request.seed)][key(request.grid)]=now+200;
    }
    std::cerr<<"FE-QA receipt "<<request.rid<<" tick="<<a.observedTick<<" result="<<a.result<<" purpose="<<p<<'\n';
    AGetInternalLogger()->Debug("FE late QA class {} receipt {} {} at {}",QA_CLASS,a.id,a.result,request.grid);
    request={};
}
bool shellMaintenance(){
    auto repair=[&](AGrid g,int threshold,const char* tag){
        // The authored FE script deliberately does not repair/replace the four
        // laddered shells as this would remove the ladders. Native legal wallnut
        // first-aid permits replacement only below its health threshold.
        if(ownTopFree(g))return false;
        auto* p=at(g,APUMPKIN);
        return (!p||p->Hp()<threshold)&&issue(APUMPKIN,g,tag);
    };
    for(auto g:criticalShell)if(repair(g,2000,"core-shell"))return true;
    if(AGetMainObject()->Sun()>=5000)for(auto g:tempShell)if(repair(g,600,"temp-shell"))return true;
    return false;
}
bool maintenance(){
    if(shellMaintenance())return true;
    for(auto g:fumes)if(ownTopFree(g)&&issue(AFUME_SHROOM,g,"repair-fume"))return true;
    if(relative>=nextBlover&&choose(ABLOVER,fillers,"blover"))return true;
    for(auto g:fillers)if(ownTopFree(g)&&issue(APUFF_SHROOM,g,"fodder"))return true;
    return false;
}
bool finalWave(){
    if(relative>=300&&!iceDone&&relative<=1200&&choose(AICE_SHROOM,iceCells,"ice"))return true;
    if((QA_CLASS==slow||QA_CLASS==variable)&&relative>=400&&relative<=1400&&!copyDone){
        // Two separate native actions and receipts; no direct plant timer, no
        // instant morph. Use only author-listed water nuclear positions.
        if(copyPad.row&&at(copyPad,ALILY_PAD)&&ownTopFree(copyPad)&&issue(AM_DOOM_SHROOM,copyPad,"copy-doom"))return true;
        // Separate local deterministic choice over legal candidates. This
        // matches the original public aRandom.Choice idiom without changing
        // the game's RNG or consulting hidden giant/zomboni positions.
        std::vector<AGrid> existing,needPad;
        for(auto g:copyDoomCells)if(ownTopFree(g)){
            if(at(g,ALILY_PAD)){if(usable(AM_DOOM_SHROOM,g))existing.push_back(g);}
            else if(AIsSeedUsable(AM_DOOM_SHROOM)&&usable(ALILY_PAD,g))needPad.push_back(g);
        }
        if(!existing.empty()&&issue(AM_DOOM_SHROOM,aRandom.Choice(existing),"copy-doom"))return true;
        if(!needPad.empty()&&issue(ALILY_PAD,aRandom.Choice(needPad),"copy-pad"))return true;
    }
    if(QA_CLASS==fast&&relative>=1&&relative<=1800){
        // Fixed two grass lanes: the original tests visibility of ice cars in
        // each row; this deliberately cannot infer any hidden row/type state.
        for(int i=0;i<2;i++)if(!spikeDone[i]){
            int row=i?6:1;
            for(int col:{9,8,7,6}){
                AGrid g{row,col};if(ownTopFree(g)&&issue(ASPIKEWEED,g,"spike"))return true;
            }
        }
    }
    if((QA_CLASS==slow||QA_CLASS==variable)&&relative>=1437){
        // The original chooses the threatened side using hidden giant HP.
        // This standalone visible-only slice uses predeclared fixed opposing
        // sides and waits for native cooldown/receipt instead, once per stage.
        const auto& first=QA_CLASS==slow?upperAsh:lowerAsh;
        const auto& second=QA_CLASS==slow?lowerDoom:upperDoom;
        if(!jalaDone&&choose(AJALAPENO,first,"late-jalapeno"))return true;
        if(jalaDone&&!doomDone&&choose(ADOOM_SHROOM,second,"late-doom"))return true;
        if(doomDone&&!squashDone&&choose(ASQUASH,first,"late-squash"))return true;
    }
    return false;
}
void step(){
    assert(AvZNext::Hidden()&&AGetMainObject()->Scene()==3&&AGetMainObject()->Rows()==6);
    now=AGetMainObject()->GameClock();int wave=ANowWave();relative=wave==20?ANowTime(20):INT_MIN;
    if(wave!=lastWave){lastWave=wave;std::cerr<<"FE-QA wave="<<wave<<" tick="<<now<<" relative="<<relative<<" sun="<<AGetMainObject()->Sun()<<" issued="<<issued<<" confirmed="<<confirmed<<" rejected="<<rejected<<'\n';}
    if(request.rid){auto* a=AvZNext::Ack(request.rid);if(!a)return;resolve(*a);}
    if(wave==20&&relative!=INT_MIN&&finalWave())return;
    maintenance();
}
}
void AScript(){
    // Runner invokes this once per actually observed fight frame, not every
    // engine tick. Asynchronous commands and actual receipts are distinct.
    static ALogger<AConsole> logger;ASetInternalLogger(logger);logger.SetLevel({ALogLevel::DEBUG,ALogLevel::WARNING,ALogLevel::ERROR});
    aRandom.SetSeed(2000+QA_CLASS);
    static ATickRunner upkeep;upkeep.Start(step,ATickRunner::ONLY_FIGHT,-1);
}
