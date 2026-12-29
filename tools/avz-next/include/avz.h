// NEXT independent source adapter for the explicitly listed AvZ 1 operations.
// Not the AvZ SDK or a binary compatibility layer. No external process access.
#pragma once
#include <algorithm>
#include <climits>
#include <cmath>
#include <cstdint>
#include <initializer_list>
#include <iostream>
#include <string>
#include <utility>
#include <vector>

namespace AvZ {
// Legacy PlantType encodes imitator cards starting at 48 (unlike the game's seed packet type).
enum PlantType : int {
    PEASHOOTER=0, WDSS_0=PEASHOOTER,
    SUNFLOWER=1, XRK_1=SUNFLOWER,
    CHERRY_BOMB=2, YTZD_2=CHERRY_BOMB,
    WALL_NUT=3, JG_3=WALL_NUT,
    POTATO_MINE=4, TDDL_4=POTATO_MINE,
    SNOW_PEA=5, HBSS_5=SNOW_PEA,
    CHOMPER=6, DZH_6=CHOMPER,
    REPEATER=7, SCSS_7=REPEATER,
    PUFF_SHROOM=8, XPG_8=PUFF_SHROOM,
    SUN_SHROOM=9, YGG_9=SUN_SHROOM,
    FUME_SHROOM=10, DPG_10=FUME_SHROOM,
    GRAVE_BUSTER=11, MBTSZ_11=GRAVE_BUSTER,
    HYPNO_SHROOM=12, MHG_12=HYPNO_SHROOM,
    SCAREDY_SHROOM=13, DXG_13=SCAREDY_SHROOM,
    ICE_SHROOM=14, HBG_14=ICE_SHROOM,
    DOOM_SHROOM=15, HMG_15=DOOM_SHROOM,
    LILY_PAD=16, HY_16=LILY_PAD,
    SQUASH=17, WG_17=SQUASH,
    THREEPEATER=18, SFSS_18=THREEPEATER,
    TANGLE_KELP=19, CRHZ_19=TANGLE_KELP,
    JALAPENO=20, HBLJ_20=JALAPENO,
    SPIKEWEED=21, DC_21=SPIKEWEED,
    TORCHWOOD=22, HJSZ_22=TORCHWOOD,
    TALL_NUT=23, GJG_23=TALL_NUT,
    SEA_SHROOM=24, SBG_24=SEA_SHROOM,
    PLANTERN=25, LDH_25=PLANTERN,
    CACTUS=26, XRZ_26=CACTUS,
    BLOVER=27, SYC_27=BLOVER,
    SPLIT_PEA=28, LJSS_28=SPLIT_PEA,
    STARFRUIT=29, YT_29=STARFRUIT,
    PUMPKIN=30, NGT_30=PUMPKIN,
    MAGNET_SHROOM=31, CLG_31=MAGNET_SHROOM,
    CABBAGE_PULT=32, JXCTS_32=CABBAGE_PULT,
    FLOWER_POT=33, HP_33=FLOWER_POT,
    KERNEL_PULT=34, YMTS_34=KERNEL_PULT,
    COFFEE_BEAN=35, KFD_35=COFFEE_BEAN,
    GARLIC=36, DS_36=GARLIC,
    UMBRELLA_LEAF=37, YZBHS_37=UMBRELLA_LEAF,
    MARIGOLD=38, JZH_38=MARIGOLD,
    MELON_PULT=39, XGTS_39=MELON_PULT,
    GATLING_PEA=40, JQSS_40=GATLING_PEA,
    TWIN_SUNFLOWER=41, SZXRK_41=TWIN_SUNFLOWER,
    GLOOM_SHROOM=42, YYG_42=GLOOM_SHROOM,
    CATTAIL=43, XP_43=CATTAIL,
    WINTER_MELON=44, BXGTS_44=WINTER_MELON,
    GOLD_MAGNET=45, XJC_45=GOLD_MAGNET,
    SPIKEROCK=46, DCW_46=SPIKEROCK,
    COB_CANNON=47, YMJNP_47=COB_CANNON,
    // The first 40 standard cards have an imitator spelling.
    M_PEASHOOTER=48, M_WDSS_0=M_PEASHOOTER,
    M_SUNFLOWER=49, M_XRK_1=M_SUNFLOWER,
    M_CHERRY_BOMB=50, M_YTZD_2=M_CHERRY_BOMB,
    M_WALL_NUT=51, M_JG_3=M_WALL_NUT,
    M_POTATO_MINE=52, M_TDDL_4=M_POTATO_MINE,
    M_SNOW_PEA=53, M_HBSS_5=M_SNOW_PEA,
    M_CHOMPER=54, M_DZH_6=M_CHOMPER,
    M_REPEATER=55, M_SCSS_7=M_REPEATER,
    M_PUFF_SHROOM=56, M_XPG_8=M_PUFF_SHROOM,
    M_SUN_SHROOM=57, M_YGG_9=M_SUN_SHROOM,
    M_FUME_SHROOM=58, M_DPG_10=M_FUME_SHROOM,
    M_GRAVE_BUSTER=59, M_MBTSZ_11=M_GRAVE_BUSTER,
    M_HYPNO_SHROOM=60, M_MHG_12=M_HYPNO_SHROOM,
    M_SCAREDY_SHROOM=61, M_DXG_13=M_SCAREDY_SHROOM,
    M_ICE_SHROOM=62, M_HBG_14=M_ICE_SHROOM,
    M_DOOM_SHROOM=63, M_HMG_15=M_DOOM_SHROOM,
    M_LILY_PAD=64, M_HY_16=M_LILY_PAD,
    M_SQUASH=65, M_WG_17=M_SQUASH,
    M_THREEPEATER=66, M_SFSS_18=M_THREEPEATER,
    M_TANGLE_KELP=67, M_CRHZ_19=M_TANGLE_KELP,
    M_JALAPENO=68, M_HBLJ_20=M_JALAPENO,
    M_SPIKEWEED=69, M_DC_21=M_SPIKEWEED,
    M_TORCHWOOD=70, M_HJSZ_22=M_TORCHWOOD,
    M_TALL_NUT=71, M_GJG_23=M_TALL_NUT,
    M_SEA_SHROOM=72, M_SBG_24=M_SEA_SHROOM,
    M_PLANTERN=73, M_LDH_25=M_PLANTERN,
    M_CACTUS=74, M_XRZ_26=M_CACTUS,
    M_BLOVER=75, M_SYC_27=M_BLOVER,
    M_SPLIT_PEA=76, M_LJSS_28=M_SPLIT_PEA,
    M_STARFRUIT=77, M_YT_29=M_STARFRUIT,
    M_PUMPKIN=78, M_NGT_30=M_PUMPKIN,
    M_MAGNET_SHROOM=79, M_CLG_31=M_MAGNET_SHROOM,
    M_CABBAGE_PULT=80, M_JXCTS_32=M_CABBAGE_PULT,
    M_FLOWER_POT=81, M_HP_33=M_FLOWER_POT,
    M_KERNEL_PULT=82, M_YMTS_34=M_KERNEL_PULT,
    M_COFFEE_BEAN=83, M_KFD_35=M_COFFEE_BEAN,
    M_GARLIC=84, M_DS_36=M_GARLIC,
    M_UMBRELLA_LEAF=85, M_YZBHS_37=M_UMBRELLA_LEAF,
    M_MARIGOLD=86, M_JZH_38=M_MARIGOLD,
    M_MELON_PULT=87, M_XGTS_39=M_MELON_PULT,
};
enum : int { PJ_0=0,CG_3=3,TT_4=4,WW_8=8,QS_11=11,BC_12=12,HT_14=14,
             XC_15=15,KG_17=17,BY_23=23,HY_32=32 };

struct Grid{int row,col;};
struct Position{int row;double col;};
struct CobTarget{int sourceRow,sourceCol,targetRow;double targetCol;};

namespace Next {
struct Event {int wave,offset;std::string verb;std::vector<int> args;};
struct Registration {
    int wave=1,offset=0; bool timeSet=false, deckSet=false;
    int repeatMode=-1;
    std::vector<Event> operations;
    std::vector<int> deck;
    std::vector<int> naturalRoster;
    std::vector<int> collectorInitial;
    std::pair<int,int> collectorLast{0,0};
    std::vector<std::string> missing;
    void requiresFeature(std::string s) {
        if(std::find(missing.begin(),missing.end(),s)==missing.end()) missing.push_back(std::move(s));
    }
};
inline Registration plan;
inline bool seed(int id) {return id>=0&&id<=87;}
inline bool grid(int row,int col) {return row>=1&&row<=6&&col>=1&&col<=9;}
inline void add(std::string verb,std::vector<int> args) {
    if(plan.wave<1||plan.wave>999||plan.offset<-1800||plan.offset>30000) {
        plan.requiresFeature("invalid-wave-time");return;
    }
    if(plan.operations.size()>=256){plan.requiresFeature("plan-over-256-entries");return;}
    plan.operations.push_back({plan.wave,plan.offset,std::move(verb),std::move(args)});
}
inline bool fixedCol(double col,int& out) {
    if(!std::isfinite(col)||col<0.5||col>9.5)return false;
    auto rounded=std::round(col*100);
    // Accept the float representation error of 7.7f, etc., after promotion
    // to double. 0.0001 cent is far below the 0.1-cent gap from a genuine
    // third decimal place; no meaningful extra precision is rounded away.
    if(std::abs(col*100-rounded)>1e-4)return false;
    out=static_cast<int>(rounded);return true;
}
template<class Range>
inline bool grids(const Range& input,std::vector<int>& args,std::size_t limit=24) {
    if(input.size()==0||input.size()>limit)return false;
    std::vector<int> seen;
    for(const auto& g:input) {
        if(!grid(g.row,g.col))return false;
        int key=g.row*10+g.col;
        if(std::find(seen.begin(),seen.end(),key)!=seen.end())return false;
        seen.push_back(key);args.push_back(g.row);args.push_back(g.col);
    }
    return true;
}
inline bool write(std::ostream& out,std::ostream& err) {
    if(!plan.missing.empty()){
        for(auto& m:plan.missing) err << "unsupported: " << m << '\n';
        // Report recognized capabilities without emitting a partly executable plan.
        if(plan.deckSet)err<<"recognized: deck ("<<plan.deck.size()<<" slots)\n";
        std::vector<std::pair<std::string,int>> recognized;
        for(auto& op:plan.operations) {
            auto it=std::find_if(recognized.begin(),recognized.end(),[&](const auto& pair){return pair.first==op.verb;});
            if(it==recognized.end())recognized.push_back({op.verb,1});else ++it->second;
        }
        for(auto& [verb,count]:recognized)err<<"recognized: "<<verb<<" ("<<count<<" operations)\n";
        return false;
    }
    if(plan.operations.empty()&&!plan.deckSet){err<<"invalid: empty plan\n";return false;}
    const bool natural=!plan.naturalRoster.empty();
    const bool v1=!natural&&plan.repeatMode<0&&!plan.deckSet&&plan.collectorInitial.empty()&&std::all_of(plan.operations.begin(),plan.operations.end(),
      [](const Event& e){return e.verb=="card"&&e.offset>=0;});
    out << "NEXT-AVZ-PLAN " << (natural?4:v1?1:plan.repeatMode>=0?3:2) << '\n';
    if(natural||plan.repeatMode>=0)out<<"repeat "<<(plan.repeatMode<0?"once":plan.repeatMode==0?"main":"survival")<<"\n";
    if(natural){out<<"natural-roster";for(int type:plan.naturalRoster)out<<' '<<type;out<<'\n';}
    if(!plan.collectorInitial.empty()){out<<"collector";for(int n:plan.collectorInitial)out<<' '<<n;out<<'\n';}
    if(plan.deckSet){out<<"deck";for(int id:plan.deck)out<<' '<<id;out<<'\n';}
    for(const auto& e:plan.operations) {
        if(!v1)out<<"op ";
        out<<e.wave<<' '<<e.offset;
        if(!v1)out<<' '<<(natural&&e.verb=="recover"?"boundrecover":natural&&e.verb=="fire"?"boundfire":e.verb);
        for(int id:e.args)out<<' '<<id;
        out<<'\n';
    }
    return bool(out);
}
}
inline void SetTime(int time,int wave) {Next::plan.wave=wave;Next::plan.offset=time;Next::plan.timeSet=true;}
inline void SetTime(int time) { SetTime(time,Next::plan.wave); }
inline void Delay(int delay) {
    if(!Next::plan.timeSet) {Next::plan.requiresFeature("delay-without-time");return;}
    long long n=static_cast<long long>(Next::plan.offset)+delay;
    if(n<INT_MIN||n>INT_MAX) {Next::plan.requiresFeature("time-overflow");return;}
    Next::plan.offset=static_cast<int>(n);
}
inline void RegisterCard(int seed,int row,int col) {
    if(!Next::grid(row,col)||(!Next::seed(seed)&&!(seed>=101&&seed<=110))) {
        Next::plan.requiresFeature("invalid-card-or-time");return;
    }
    Next::add("card",{seed,row,col});
}
inline void Card(PlantType seed,int row,int col) { RegisterCard(static_cast<int>(seed),row,col); }
inline void Card(int slot,int row,int col) {
    if(slot<1||slot>10) {Next::plan.requiresFeature("invalid-card-slot");return;}
    RegisterCard(100+slot,row,col);
}
struct NamedCard { PlantType type;int row,col; };
inline void Card(std::initializer_list<NamedCard> items){for(const auto& c:items) Card(c.type,c.row,c.col);}
inline void Card(const std::vector<NamedCard>& items){for(const auto& c:items) Card(c.type,c.row,c.col);}
// One native first-legal choice, not a sequence of separate planting requests.
template<class Range> inline void RegisterAlternatives(int seed,const Range& cells){
    std::vector<int> args{seed};
    if((!Next::seed(seed)&&!(seed>=101&&seed<=110))||!Next::grids(cells,args)){
        Next::plan.requiresFeature("invalid-card-alternatives");return;
    }
    Next::add("cardany",std::move(args));
}
inline void Card(PlantType seed,std::initializer_list<Grid> cells){RegisterAlternatives(static_cast<int>(seed),cells);}
inline void Card(int slot,std::initializer_list<Grid> cells){RegisterAlternatives(slot>=1&&slot<=10?100+slot:-1,cells);}
inline void Card(PlantType seed,const std::vector<Grid>& cells){RegisterAlternatives(static_cast<int>(seed),cells);}
inline void Card(int slot,const std::vector<Grid>& cells){RegisterAlternatives(slot>=1&&slot<=10?100+slot:-1,cells);}
// AvZ 221001's default waits for the old mainObject to disappear. Explicit
// MAIN_UI_OR_FIGHT_UI also permits the next round in the same Board. NEXT
// accepts bounded ordinary survival sessions only; stop the host (Ctrl+C)
// instead of relying on the original injected C-key scheduler.
enum EffectiveMode { MAIN_UI=0, MAIN_UI_OR_FIGHT_UI=1 };
inline void OpenMultipleEffective(char close_key='C',int mode=MAIN_UI){
    if(close_key!='C'||(mode!=MAIN_UI&&mode!=MAIN_UI_OR_FIGHT_UI)||Next::plan.repeatMode>=0){
        Next::plan.requiresFeature("unsupported-repeat-options");return;
    }
    Next::plan.repeatMode=mode;
}
// A deliberately selected PORT mode, not original SetZombies semantics.
// Default remains fail-closed. The checked host must explicitly acknowledge
// that the game is using its natural roster and disclose the differences.
inline void SetZombies(const std::vector<int>& types){
#ifdef PVZ_NEXT_NATURAL_ROSTER_PORT
    if(!Next::plan.naturalRoster.empty()||types.empty()||types.size()>33||
       std::any_of(types.begin(),types.end(),[](int t){return t<0||t>32;})){
        Next::plan.requiresFeature("invalid-roster-port");return;}
    auto sorted=types;std::sort(sorted.begin(),sorted.end());
    if(std::adjacent_find(sorted.begin(),sorted.end())!=sorted.end()){
        Next::plan.requiresFeature("invalid-roster-port");return;}
    Next::plan.naturalRoster=std::move(sorted);
#else
    static_cast<void>(types); Next::plan.requiresFeature("research-only-prescribed-roster");
#endif
}
namespace Next {
template<class Range>
inline void registerDeck(const Range& cards){
    if(Next::plan.deckSet||cards.size()==0||cards.size()>10){Next::plan.requiresFeature("invalid-or-repeated-deck");return;}
    std::vector<int> result;int imitators=0;
    for(int c:cards){
        if(!Next::seed(c)||std::find(result.begin(),result.end(),c)!=result.end()||(c>=48&&++imitators>1)){
            Next::plan.requiresFeature("invalid-or-repeated-deck");return;
        }
        result.push_back(c);
    }
    Next::plan.deck=std::move(result);Next::plan.deckSet=true;
}
}
inline void SelectCards(std::initializer_list<int> cards){Next::registerDeck(cards);}
inline void SelectCards(const std::vector<int>& cards){Next::registerDeck(cards);}
inline void SelectCards(const std::vector<PlantType>& cards){Next::registerDeck(cards);}
class PaoOperator{
    inline static int sequence=0;
    int id=++sequence;
    void target(const char* verb,int row,double col){
        int fixed=0;
        if(id>24||row<1||row>6||!Next::fixedCol(col,fixed)){Next::plan.requiresFeature("invalid-cob-target");return;}
        Next::add(verb,{id,row,fixed});
    }
    template<class Range>
    void configure(const Range& list){
        std::vector<int> args{id};
        if(id>24||!Next::grids(list,args)||std::any_of(list.begin(),list.end(),[](const Grid& g){return g.col>8;})){
            Next::plan.requiresFeature("invalid-cob-list");return;
        }
        Next::add("list",std::move(args));
    }
public:
    PaoOperator()=default;
    PaoOperator(const PaoOperator&)=delete;
    PaoOperator& operator=(const PaoOperator&)=delete;
    void resetPaoList(std::initializer_list<Grid> list){configure(list);}
    void resetPaoList(const std::vector<Grid>& list){configure(list);}
    void autoGetPaoList(){if(id>24){Next::plan.requiresFeature("invalid-cob-list");return;}Next::add("auto",{id});}
    void pao(int row,double col){target("fire",row,col);}
    void pao(std::initializer_list<Position> targets){for(auto p:targets)pao(p.row,p.col);}
    void pao(const std::vector<Position>& targets){for(auto p:targets)pao(p.row,p.col);}
    void recoverPao(int row,double col){target("recover",row,col);}
    void recoverPao(std::initializer_list<Position> targets){for(auto p:targets)recoverPao(p.row,p.col);}
    void recoverPao(const std::vector<Position>& targets){for(auto p:targets)recoverPao(p.row,p.col);}
    void rawPao(int sourceRow,int sourceCol,int targetRow,double col){
        int fixed=0;
        if(!Next::grid(sourceRow,sourceCol)||sourceCol>8||targetRow<1||targetRow>6||!Next::fixedCol(col,fixed)){
            Next::plan.requiresFeature("invalid-cob-target");return;
        }
        Next::add("rawcob",{sourceRow,sourceCol,targetRow,fixed});
    }
    void rawPao(std::initializer_list<CobTarget> targets){
        for(auto p:targets)rawPao(p.sourceRow,p.sourceCol,p.targetRow,p.targetCol);
    }
    void rawPao(const std::vector<CobTarget>& targets){
        for(auto p:targets)rawPao(p.sourceRow,p.sourceCol,p.targetRow,p.targetCol);
    }
};
inline PaoOperator pao_operator;
class IceFiller{
    inline static int sequence=0;
    const int id=++sequence;
    template<class Range>
    void configure(const Range& list){
        std::vector<int> args;
        if(id!=1||!Next::grids(list,args,54)){Next::plan.requiresFeature("invalid-or-multiple-ice-lists");return;}
        Next::add("ice",std::move(args));
    }
public:
    IceFiller()=default;
    IceFiller(const IceFiller&)=delete;
    IceFiller& operator=(const IceFiller&)=delete;
    void start(std::initializer_list<Grid> list){configure(list);}
    void start(const std::vector<Grid>& list){configure(list);}
    void coffee(){
        if(id!=1){Next::plan.requiresFeature("multiple-ice-lists");return;}
        Next::add("coffee",{});
    }
};
inline IceFiller ice_filler;
// 221001 legacy names. Before SetTime, configuration is initial; afterwards
// each change is a genuine game-tick plan operation, not host polling.
enum TickStatus { STOPPED=0, PAUSED=1, RUNNING=2 };
class ItemCollector {
    int state=RUNNING,interval=10;
    bool ordered(){
        if(!Next::plan.timeSet)return true;
        auto when=std::make_pair(Next::plan.wave,Next::plan.offset);
        if(when<Next::plan.collectorLast){
            Next::plan.requiresFeature("collector-time-order");return false;
        }
        Next::plan.collectorLast=when;
        return true;
    }
    void update(){
        std::vector<int> cfg{state==RUNNING?1:0,interval,63};
        if(Next::plan.timeSet)Next::add("collectcfg",std::move(cfg));
        else Next::plan.collectorInitial=std::move(cfg);
    }
public:
    void start(){if(ordered()){state=RUNNING;update();}}
    void stop(){if(ordered()){state=STOPPED;update();}}
    void pause(){if(ordered()&&state==RUNNING){state=PAUSED;update();}}
    void goOn(){if(ordered()&&state==PAUSED){state=RUNNING;update();}}
    void setInterval(int n){if(n<1||n>3000){Next::plan.requiresFeature("invalid-collector-interval");return;}if(ordered()){interval=n;update();}}
    int getStatus()const{return state;}
};
inline ItemCollector item_collector;

inline void ice3(int){Next::plan.requiresFeature("ice3-timing");}
} // namespace AvZ
