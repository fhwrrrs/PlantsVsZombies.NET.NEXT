// NEXT AvZ2 observed-frame adapter; independent implementation, no injection/ABI emulation.
// Public names/numeric identities checked against official AvZ public signatures at aa6be526.
// This deliberately does not advertise __AVZ_VERSION__: it is not AvZ 2.8.2.
#pragma once
// Independent NEXT source-map API; not an original AvZ version identifier.
#define PVZ_NEXT_SOURCE_MAP_V1 1
#include <algorithm>
#include <array>
#include <climits>
#include <cmath>
#include <compare>
#include <chrono>
#include <filesystem>
#include <iterator>
#include <concepts>
#include <coroutine>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <functional>
#include <exception>
#include <iostream>
#include <limits>
#include <map>
#include <memory>
#include <optional>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <type_traits>
#include <utility>
#include <vector>

enum APlantType : int {
    APEASHOOTER=0, AWDSS_0=APEASHOOTER,
    ASUNFLOWER=1, AXRK_1=ASUNFLOWER,
    ACHERRY_BOMB=2, AYTZD_2=ACHERRY_BOMB,
    AWALL_NUT=3, AJG_3=AWALL_NUT,
    APOTATO_MINE=4, ATDDL_4=APOTATO_MINE,
    ASNOW_PEA=5, AHBSS_5=ASNOW_PEA,
    ACHOMPER=6, ADZH_6=ACHOMPER,
    AREPEATER=7, ASCSS_7=AREPEATER,
    APUFF_SHROOM=8, AXPG_8=APUFF_SHROOM,
    ASUN_SHROOM=9, AYGG_9=ASUN_SHROOM,
    AFUME_SHROOM=10, ADPG_10=AFUME_SHROOM,
    AGRAVE_BUSTER=11, AMBTSZ_11=AGRAVE_BUSTER,
    AHYPNO_SHROOM=12, AMHG_12=AHYPNO_SHROOM,
    ASCAREDY_SHROOM=13, ADXG_13=ASCAREDY_SHROOM,
    AICE_SHROOM=14, AHBG_14=AICE_SHROOM,
    ADOOM_SHROOM=15, AHMG_15=ADOOM_SHROOM,
    ALILY_PAD=16, AHY_16=ALILY_PAD,
    ASQUASH=17, AWG_17=ASQUASH,
    ATHREEPEATER=18, ASFSS_18=ATHREEPEATER,
    ATANGLE_KELP=19, ACRHZ_19=ATANGLE_KELP,
    AJALAPENO=20, AHBLJ_20=AJALAPENO,
    ASPIKEWEED=21, ADC_21=ASPIKEWEED,
    ATORCHWOOD=22, AHJSZ_22=ATORCHWOOD,
    ATALL_NUT=23, AGJG_23=ATALL_NUT,
    ASEA_SHROOM=24, ASBG_24=ASEA_SHROOM,
    APLANTERN=25, ALDH_25=APLANTERN,
    ACACTUS=26, AXRZ_26=ACACTUS,
    ABLOVER=27, ASYC_27=ABLOVER,
    ASPLIT_PEA=28, ALJSS_28=ASPLIT_PEA,
    ASTARFRUIT=29, AYT_29=ASTARFRUIT,
    APUMPKIN=30, ANGT_30=APUMPKIN,
    AMAGNET_SHROOM=31, ACLG_31=AMAGNET_SHROOM,
    ACABBAGE_PULT=32, AJXCTS_32=ACABBAGE_PULT,
    AFLOWER_POT=33, AHP_33=AFLOWER_POT,
    AKERNEL_PULT=34, AYMTS_34=AKERNEL_PULT,
    ACOFFEE_BEAN=35, AKFD_35=ACOFFEE_BEAN,
    AGARLIC=36, ADS_36=AGARLIC,
    AUMBRELLA_LEAF=37, AYZBHS_37=AUMBRELLA_LEAF,
    AMARIGOLD=38, AJZH_38=AMARIGOLD,
    AMELON_PULT=39, AXGTS_39=AMELON_PULT,
    AGATLING_PEA=40, AJQSS_40=AGATLING_PEA,
    ATWIN_SUNFLOWER=41, ASZXRK_41=ATWIN_SUNFLOWER,
    AGLOOM_SHROOM=42, AYYG_42=AGLOOM_SHROOM,
    ACATTAIL=43, AXP_43=ACATTAIL,
    AWINTER_MELON=44, ABXGTS_44=AWINTER_MELON,
    AGOLD_MAGNET=45, AXJC_45=AGOLD_MAGNET,
    ASPIKEROCK=46, ADCW_46=ASPIKEROCK,
    ACOB_CANNON=47, AYMJNP_47=ACOB_CANNON,
    AIMITATOR=48,
    AM_PEASHOOTER=49, AM_WDSS_0=AM_PEASHOOTER,
    AM_SUNFLOWER=50, AM_XRK_1=AM_SUNFLOWER,
    AM_CHERRY_BOMB=51, AM_YTZD_2=AM_CHERRY_BOMB,
    AM_WALL_NUT=52, AM_JG_3=AM_WALL_NUT,
    AM_POTATO_MINE=53, AM_TDDL_4=AM_POTATO_MINE,
    AM_SNOW_PEA=54, AM_HBSS_5=AM_SNOW_PEA,
    AM_CHOMPER=55, AM_DZH_6=AM_CHOMPER,
    AM_REPEATER=56, AM_SCSS_7=AM_REPEATER,
    AM_PUFF_SHROOM=57, AM_XPG_8=AM_PUFF_SHROOM,
    AM_SUN_SHROOM=58, AM_YGG_9=AM_SUN_SHROOM,
    AM_FUME_SHROOM=59, AM_DPG_10=AM_FUME_SHROOM,
    AM_GRAVE_BUSTER=60, AM_MBTSZ_11=AM_GRAVE_BUSTER,
    AM_HYPNO_SHROOM=61, AM_MHG_12=AM_HYPNO_SHROOM,
    AM_SCAREDY_SHROOM=62, AM_DXG_13=AM_SCAREDY_SHROOM,
    AM_ICE_SHROOM=63, AM_HBG_14=AM_ICE_SHROOM,
    AM_DOOM_SHROOM=64, AM_HMG_15=AM_DOOM_SHROOM,
    AM_LILY_PAD=65, AM_HY_16=AM_LILY_PAD,
    AM_SQUASH=66, AM_WG_17=AM_SQUASH,
    AM_THREEPEATER=67, AM_SFSS_18=AM_THREEPEATER,
    AM_TANGLE_KELP=68, AM_CRHZ_19=AM_TANGLE_KELP,
    AM_JALAPENO=69, AM_HBLJ_20=AM_JALAPENO,
    AM_SPIKEWEED=70, AM_DC_21=AM_SPIKEWEED,
    AM_TORCHWOOD=71, AM_HJSZ_22=AM_TORCHWOOD,
    AM_TALL_NUT=72, AM_GJG_23=AM_TALL_NUT,
    AM_SEA_SHROOM=73, AM_SBG_24=AM_SEA_SHROOM,
    AM_PLANTERN=74, AM_LDH_25=AM_PLANTERN,
    AM_CACTUS=75, AM_XRZ_26=AM_CACTUS,
    AM_BLOVER=76, AM_SYC_27=AM_BLOVER,
    AM_SPLIT_PEA=77, AM_LJSS_28=AM_SPLIT_PEA,
    AM_STARFRUIT=78, AM_YT_29=AM_STARFRUIT,
    AM_PUMPKIN=79, AM_NGT_30=AM_PUMPKIN,
    AM_MAGNET_SHROOM=80, AM_CLG_31=AM_MAGNET_SHROOM,
    AM_CABBAGE_PULT=81, AM_JXCTS_32=AM_CABBAGE_PULT,
    AM_FLOWER_POT=82, AM_HP_33=AM_FLOWER_POT,
    AM_KERNEL_PULT=83, AM_YMTS_34=AM_KERNEL_PULT,
    AM_COFFEE_BEAN=84, AM_KFD_35=AM_COFFEE_BEAN,
    AM_GARLIC=85, AM_DS_36=AM_GARLIC,
    AM_UMBRELLA_LEAF=86, AM_YZBHS_37=AM_UMBRELLA_LEAF,
    AM_MARIGOLD=87, AM_JZH_38=AM_MARIGOLD,
    AM_MELON_PULT=88, AM_XGTS_39=AM_MELON_PULT,
};
enum AZombieType : int {
    AZOMBIE=0,AFLAG_ZOMBIE=1,ACONEHEAD_ZOMBIE=2,APOLE_VAULTING_ZOMBIE=3,ABUCKETHEAD_ZOMBIE=4,
    ANEWSPAPER_ZOMBIE=5,ASCREEN_DOOR_ZOMBIE=6,AFOOTBALL_ZOMBIE=7,ADANCING_ZOMBIE=8,
    ABACKUP_DANCER=9,ADUCKY_TUBE_ZOMBIE=10,ASNORKEL_ZOMBIE=11,AZOMBONI=12,AZOMBIE_BOBSLED_TEAM=13,
    ADOLPHIN_RIDER_ZOMBIE=14,AJACK_IN_THE_BOX_ZOMBIE=15,ABALLOON_ZOMBIE=16,ADIGGER_ZOMBIE=17,
    APOGO_ZOMBIE=18,AZOMBIE_YETI=19,ABUNGEE_ZOMBIE=20,ALADDER_ZOMBIE=21,ACATAPULT_ZOMBIE=22,
    AGARGANTUAR=23,AIMP=24,ADR_ZOMBOSS=25,APEASHOOTER_ZOMBIE=26,AWALL_NUT_ZOMBIE=27,
    AJALAPENO_ZOMBIE=28,AGATLING_PEA_ZOMBIE=29,ASQUASH_ZOMBIE=30,ATALL_NUT_ZOMBIE=31,AGIGA_GARGANTUAR=32
};
// Original public shorthand names for the same visible zombie identifiers.
inline constexpr AZombieType APJ_0=AZOMBIE;
inline constexpr AZombieType AQZ_1=AFLAG_ZOMBIE;
inline constexpr AZombieType ALZ_2=ACONEHEAD_ZOMBIE;
inline constexpr AZombieType ACG_3=APOLE_VAULTING_ZOMBIE;
inline constexpr AZombieType ATT_4=ABUCKETHEAD_ZOMBIE;
inline constexpr AZombieType ADB_5=ANEWSPAPER_ZOMBIE;
inline constexpr AZombieType ATM_6=ASCREEN_DOOR_ZOMBIE;
inline constexpr AZombieType AGL_7=AFOOTBALL_ZOMBIE;
inline constexpr AZombieType AWW_8=ADANCING_ZOMBIE;
inline constexpr AZombieType ABW_9=ABACKUP_DANCER;
inline constexpr AZombieType AYZ_10=ADUCKY_TUBE_ZOMBIE;
inline constexpr AZombieType AQS_11=ASNORKEL_ZOMBIE;
inline constexpr AZombieType ABC_12=AZOMBONI;
inline constexpr AZombieType AXQ_13=AZOMBIE_BOBSLED_TEAM;
inline constexpr AZombieType AHT_14=ADOLPHIN_RIDER_ZOMBIE;
inline constexpr AZombieType AXC_15=AJACK_IN_THE_BOX_ZOMBIE;
inline constexpr AZombieType AQQ_16=ABALLOON_ZOMBIE;
inline constexpr AZombieType AKG_17=ADIGGER_ZOMBIE;
inline constexpr AZombieType ATT_18=APOGO_ZOMBIE;
inline constexpr AZombieType AXR_19=AZOMBIE_YETI;
inline constexpr AZombieType ABJ_20=ABUNGEE_ZOMBIE;
inline constexpr AZombieType AFT_21=ALADDER_ZOMBIE;
inline constexpr AZombieType ATL_22=ACATAPULT_ZOMBIE;
inline constexpr AZombieType ABY_23=AGARGANTUAR;
inline constexpr AZombieType AXG_24=AIMP;
inline constexpr AZombieType AJB_25=ADR_ZOMBOSS;
inline constexpr AZombieType AHY_32=AGIGA_GARGANTUAR;
struct APosition;
struct AGrid {
    int row,col;
    bool operator==(const AGrid&)const=default;
    auto operator<=>(const AGrid&)const=default;
    operator APosition()const;
};
// Hash the values, not the native object representation or game memory.
// Compatible equal keys need equal hashes, not the legacy ABI's hash bytes.
template<> struct std::hash<AGrid> {
    std::size_t operator()(const AGrid& g)const noexcept{
        const auto r=std::hash<int>{}(g.row),c=std::hash<int>{}(g.col);
        return r^(c+static_cast<std::size_t>(0x9e3779b9u)+(r<<6)+(r>>2));
    }
};
[[nodiscard]] inline bool ARangeIn(int num,const std::vector<int>& lst){
    return std::find(lst.begin(),lst.end(),num)!=lst.end();
}
struct APosition {int row;float col;};
inline AGrid::operator APosition()const{return {row,static_cast<float>(col)};}
struct ATime {
    int time=0,wave=0;
    // Private-engine time is unavailable; delay values may carry an observed absolute deadline.
    std::optional<long long> observedDeadline;
    ATime()=default;
    ATime(int w,int t):time(t),wave(w){}
};
using AOperation=std::function<void()>;
using APredication=std::function<bool()>;
#include "avz_local_utils.h"
namespace AvZNext { class ZombieTypePreview; class PrivateZombieWavePlan; namespace Detail {struct Frame;struct Runtime;bool isCurrentObservation(long long epoch,int tick);} }
enum class AReloadMode { NONE, MAIN_UI, MAIN_UI_OR_FIGHT_UI };
// Observed fight lifecycle, not an injection lifecycle. All registrations
// have scoped lifetime. The host must explicitly negotiate actual native
// exit evidence; script stop and disconnected pipes are not a fight exit.
namespace AvZNext {
struct PrivateTerminalObservation {
    long long boardSession,epoch;
    int tick,round,wave,sun,flagsCompleted;
    std::string reason,scene;
};
}
namespace AvZNext::Detail {
inline std::optional<PrivateTerminalObservation> terminalObservation;
inline bool inPrivateExitHook=false;
enum class HookEvent { BeforeScript,AfterScript,EnterFight,ExitFight,BeforeTick,AfterTick };
class StateHookBase;
struct HookRegistration { unsigned long long id;int order;StateHookBase* hook; };
inline auto& stateHooks(){static std::vector<HookRegistration> hooks;return hooks;}
inline unsigned long long& nextHookId(){static unsigned long long serial=0;return serial;}
inline bool fightHooksEnabled=false,hookRegistrationClosed=false,activeScriptEnabled=false;
inline bool reloadMetadataEnabled=false;
inline bool scriptHudEnabled=false;
inline AReloadMode reloadIntent=AReloadMode::NONE;
inline std::string observedExitReason;
class StateHookBase {
    unsigned long long id_;
protected:
    virtual void _BeforeScript(){}
    virtual void _AfterScript(){}
    virtual void _EnterFight(){}
    virtual void _ExitFight(){}
    virtual void _BeforeTick(){}
    virtual void _AfterTick(){}
public:
    explicit StateHookBase(int order):id_(++nextHookId()){
        if(hookRegistrationClosed)throw std::logic_error("state hook registration requires script initialization");
        auto& hooks=stateHooks();
        if(hooks.size()>=128)throw std::runtime_error("state hook registration limit");
        hooks.push_back({id_,order,this});
    }
    StateHookBase(const StateHookBase&)=delete;
    StateHookBase& operator=(const StateHookBase&)=delete;
    virtual ~StateHookBase(){std::erase_if(stateHooks(),[this](const auto& h){return h.id==id_;});}
    void dispatch(HookEvent e){
        switch(e){
        case HookEvent::BeforeScript:_BeforeScript();break;
        case HookEvent::AfterScript:_AfterScript();break;
        case HookEvent::EnterFight:_EnterFight();break;
        case HookEvent::ExitFight:_ExitFight();break;
        case HookEvent::BeforeTick:_BeforeTick();break;
        case HookEvent::AfterTick:_AfterTick();break;
        }
    }
};
inline void dispatchHooks(HookEvent e){
    if(!fightHooksEnabled)return;
    auto ordered=stateHooks();
    std::stable_sort(ordered.begin(),ordered.end(),[](const auto& a,const auto& b){return a.order<b.order;});
    // A prior callback can destroy a registered object. Never dispatch a
    // pointer without rechecking its non-reusable registration identity.
    for(const auto& h:ordered)
        if(std::any_of(stateHooks().begin(),stateHooks().end(),[&](const auto& live){return live.id==h.id;}))
            h.hook->dispatch(e);
}
}
template<int Order> class AOrderedStateHook: public AvZNext::Detail::StateHookBase {
public:
    static constexpr int HOOK_ORDER=Order;
    AOrderedStateHook():StateHookBase(Order){}
};
using AStateHook=AOrderedStateHook<0>;
inline void ASetReloadMode(AReloadMode mode){
    using namespace AvZNext::Detail;
    if(hookRegistrationClosed)throw std::logic_error("reload mode requires script registration");
    if(mode!=AReloadMode::NONE&&mode!=AReloadMode::MAIN_UI&&mode!=AReloadMode::MAIN_UI_OR_FIGHT_UI)
        throw std::invalid_argument("invalid reload mode");
    if(mode!=AReloadMode::NONE&&!reloadMetadataEnabled)
        throw std::logic_error("non-NONE reload mode requires host --max-rounds and --fight-hooks");
    reloadIntent=mode;
}
// Namespace-scope registration helpers for ordinary observed lifecycle
// callbacks. No AOnAfterInject/AOnBeforeExit: no injected DLL exists.
#define PVZNEXT_HOOK_CAT2(a,b) a##b
#define PVZNEXT_HOOK_CAT(a,b) PVZNEXT_HOOK_CAT2(a,b)
#define PVZNEXT_HOOK_DEFINE(event,number,...) namespace { \
    struct PVZNEXT_HOOK_CAT(PvzNextHook_,number):AStateHook { \
        void _##event() override { __VA_ARGS__; } \
    } PVZNEXT_HOOK_CAT(pvzNextHook_,number); \
}
#define AOnBeforeScript(...) PVZNEXT_HOOK_DEFINE(BeforeScript,__COUNTER__,__VA_ARGS__)
#define AOnAfterScript(...) PVZNEXT_HOOK_DEFINE(AfterScript,__COUNTER__,__VA_ARGS__)
#define AOnEnterFight(...) PVZNEXT_HOOK_DEFINE(EnterFight,__COUNTER__,__VA_ARGS__)
#define AOnExitFight(...) PVZNEXT_HOOK_DEFINE(ExitFight,__COUNTER__,__VA_ARGS__)
#define AOnBeforeTick(...) PVZNEXT_HOOK_DEFINE(BeforeTick,__COUNTER__,__VA_ARGS__)
#define AOnAfterTick(...) PVZNEXT_HOOK_DEFINE(AfterTick,__COUNTER__,__VA_ARGS__)

namespace AvZNext {
// Empty unless the host has confirmed a real battle departure.
inline PrivateTerminalObservation PrivateFightExitObservation(){
    if(!Detail::inPrivateExitHook||!Detail::terminalObservation)
        throw std::logic_error("no explicitly authorized native terminal observation in this fight exit hook");
    return *Detail::terminalObservation;
}
inline const std::string& ObservedFightExitReason(){return Detail::observedExitReason;}
inline const std::string& RequireObservedFightExitReason(){
    const auto& reason=ObservedFightExitReason();
    if(reason.empty())throw std::logic_error("no confirmed fight exit observation");
    return reason;
}
}

// Explicitly migrated worker start, not injected-process lifecycle.
namespace AvZNext::Detail {
inline bool workerHooksEnabled=false,scriptNoticesEnabled=false,menuReturnEnabled=false;
inline int menuStartMode=-1,noticeCount=0;
inline auto& workerHooks(){static std::vector<AOperation> hooks;return hooks;}
inline bool registerWorkerHook(AOperation op){
    auto& hooks=workerHooks();if(hooks.size()>=64)throw std::runtime_error("worker hook capacity");
    hooks.push_back(std::move(op));return true;
}
inline void dispatchWorkerHooks(){
    if(!workerHooks().empty()&&!workerHooksEnabled)throw std::logic_error("AOnAfterInject requires --worker-start-hooks; actual injection unsupported");
    for(const auto& hook:workerHooks())hook();
}
}
#define AOnAfterInject(...) namespace { [[maybe_unused]] const bool PVZNEXT_HOOK_CAT(pvzNextWorkerHook_,__COUNTER__)=AvZNext::Detail::registerWorkerHook([]{__VA_ARGS__;}); }
// Local nonblocking user notice. No fake GUI modal or synthetic button result.
struct AMsgBox {
    static void Show(const std::string& message){
        using namespace AvZNext::Detail;
        if(!scriptNoticesEnabled)throw std::logic_error("AMsgBox requires --script-notices; nonblocking local notice");
        if(message.empty()||message.size()>192||noticeCount>=64||
           std::any_of(message.begin(),message.end(),[](unsigned char b){return b<32||b==127;}))
            throw std::invalid_argument("script notice length, count or control character");
        ++noticeCount;std::fprintf(stderr,"NEXT SCRIPT NOTICE: %s\n",message.c_str());
    }
};
// The host's explicitly selected mode is opened through ordinary menu UI before
// the worker starts. The compatibility call verifies intent, never sets mode.
inline void AEnterGame(int mode=13,bool hasContinueDialog=false){
    (void)hasContinueDialog; // every native continue/overwrite modal requires human review
    using namespace AvZNext::Detail;
    if(hookRegistrationClosed||menuStartMode!=mode||mode<0||mode>15)
        throw std::logic_error("AEnterGame requires matching explicit --menu-start at worker initialization; no automatic restart or confirmation");
}
// Local value proxy (not a game object or an exposed native pointer). Arrow
// syntax supports immediate historical FE expressions; retained proxy values
// cannot report a previous frame's rate as a current observation.
class AAnimation {
    float rate_;long long epoch_;int tick_;
public:
    AAnimation(float rate,long long epoch,int tick):rate_(rate),epoch_(epoch),tick_(tick){}
    const AAnimation* operator->()const noexcept{return this;}
    float CirculationRate()const {
        if(!AvZNext::Detail::isCurrentObservation(epoch_,tick_))throw std::runtime_error("stale observed animation");
        if(!std::isfinite(rate_)||rate_<0||rate_>1)throw std::runtime_error("visible animation unavailable");
        return rate_;
    }
};
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
class APlant;
namespace AvZNext::Detail {
const APlant& authorPlantValue(long long epoch,int id,int type,int row,int col);
unsigned long long authorPlantGeneration();
}
#endif
class APlant {
public:
    struct HorizontalDefense {int effectiveDefenseLeft,effectiveDefenseWidth;};
private:
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
    long long authorProxyEpoch_=-1;
    const APlant& authorValue()const{
        return authorProxyEpoch_<0?*this:AvZNext::Detail::authorPlantValue(authorProxyEpoch_,id_,type_,row_,col_);
    }
public:
    APlant AsAuthorIdentity(long long e)const {auto c=*this;c.authorProxyEpoch_=e;return c;}
private:
#endif
    std::optional<HorizontalDefense> defense_;
    std::optional<std::pair<int,int>> position_;
    int id_,type_,row_,col_,hp_;bool sleeping_;
    int originalXOffset_=0;
    std::optional<int> maxHp_;
    std::optional<bool> cobReady_;
    std::optional<int> cobCooldown_,cobState_,cobStateCountdown_;
    std::optional<std::pair<long long,int>> privateStamp_;
    void requirePrivateCurrent()const{if(privateStamp_&&!AvZNext::Detail::isCurrentObservation(privateStamp_->first,privateStamp_->second))throw std::logic_error("stale original full plant observation");}
public:
    APlant(int id,int type,int row,int col,int hp,bool sleeping):id_(id),type_(type),row_(row),col_(col),hp_(hp),sleeping_(sleeping){}
    APlant(const APlant&)=default;APlant& operator=(const APlant&)=delete;
    int Id()const{
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
        if(authorProxyEpoch_>=0)return authorValue().Id();
#endif
        requirePrivateCurrent();return id_;} int Type()const{
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
        if(authorProxyEpoch_>=0)return authorValue().Type();
#endif
        requirePrivateCurrent();return type_;} int Row()const{
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
        if(authorProxyEpoch_>=0)return authorValue().Row();
#endif
        requirePrivateCurrent();return row_;} int Col()const{
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
        if(authorProxyEpoch_>=0)return authorValue().Col();
#endif
        requirePrivateCurrent();return col_;}
    int Hp()const{
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
        if(authorProxyEpoch_>=0)return authorValue().Hp();
#endif
        requirePrivateCurrent();return hp_;} bool IsSleeping()const{
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
        if(authorProxyEpoch_>=0)return authorValue().IsSleeping();
#endif
        requirePrivateCurrent();return sleeping_;}
    bool HasHpMax()const{
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
        if(authorProxyEpoch_>=0)return authorValue().HasHpMax();
#endif
        requirePrivateCurrent();return maxHp_.has_value();}
    std::optional<HorizontalDefense> ObservedHorizontalDefense()const{
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
        if(authorProxyEpoch_>=0)return authorValue().ObservedHorizontalDefense();
#endif
        requirePrivateCurrent();auto d=defense_;if(d)d->effectiveDefenseLeft-=originalXOffset_;return d;}
    std::optional<std::pair<int,int>> ObservedPosition()const{
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
        if(authorProxyEpoch_>=0)return authorValue().ObservedPosition();
#endif
        requirePrivateCurrent();auto p=position_;if(p)p->first-=originalXOffset_;return p;}
    int NativeBoardAbscissa()const{
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
        if(authorProxyEpoch_>=0)return authorValue().NativeBoardAbscissa();
#endif
        requirePrivateCurrent();if(!position_)throw std::runtime_error("visible plant position unavailable");return position_->first;}
    int Abscissa()const{
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
        if(authorProxyEpoch_>=0)return authorValue().Abscissa();
#endif
        return NativeBoardAbscissa()-originalXOffset_;}
    APlant WithOriginalLawnOffset(int offset)const{auto copy=*this;copy.originalXOffset_=offset;return copy;}
    int Ordinate()const{
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
        if(authorProxyEpoch_>=0)return authorValue().Ordinate();
#endif
        requirePrivateCurrent();if(!position_)throw std::runtime_error("visible plant position unavailable");return position_->second;}
    APlant WithPosition(std::optional<std::pair<int,int>> position)const{auto copy=*this;copy.position_=position;return copy;}
    APlant WithHorizontalDefense(std::optional<HorizontalDefense> rect)const{auto copy=*this;copy.defense_=rect;return copy;}
    std::optional<bool> ObservedCobReady()const{
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
        if(authorProxyEpoch_>=0)return authorValue().ObservedCobReady();
#endif
        requirePrivateCurrent();return cobReady_;}
    std::optional<int> ObservedCobCooldown()const{
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
        if(authorProxyEpoch_>=0)return authorValue().ObservedCobCooldown();
#endif
        requirePrivateCurrent();return cobCooldown_;}
    std::optional<int> ObservedCobState()const{
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
        if(authorProxyEpoch_>=0)return authorValue().ObservedCobState();
#endif
        requirePrivateCurrent();return cobState_;}
    int State()const{
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
        if(authorProxyEpoch_>=0)return authorValue().State();
#endif
        requirePrivateCurrent();if(!cobState_)throw std::logic_error("current visible cannon state unavailable; use --cob-state");return *cobState_;}
    APlant WithCobState(std::optional<int> value)const{auto copy=*this;copy.cobState_=value;return copy;}
    std::optional<int> ObservedCobStateCountdown()const{
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
        if(authorProxyEpoch_>=0)return authorValue().ObservedCobStateCountdown();
#endif
        requirePrivateCurrent();return cobStateCountdown_;}
    int StateCountdown()const{
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
        if(authorProxyEpoch_>=0)return authorValue().StateCountdown();
#endif
        requirePrivateCurrent();if(!cobStateCountdown_)throw std::logic_error("current visible cannon arming countdown unavailable; use --cob-countdown");return *cobStateCountdown_;}
    APlant WithCobStateCountdown(std::optional<int> value)const{auto copy=*this;copy.cobStateCountdown_=value;return copy;}

    APlant WithCobCooldown(std::optional<int> value)const{auto copy=*this;copy.cobCooldown_=value;return copy;}
    APlant WithCobReady(std::optional<bool> value)const{auto copy=*this;copy.cobReady_=value;return copy;}
    int HpMax()const{
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
        if(authorProxyEpoch_>=0)return authorValue().HpMax();
#endif
        requirePrivateCurrent();if(!maxHp_)throw std::runtime_error("visible plant maximum health unavailable");return *maxHp_;}
    APlant WithPrivateStamp(long long epoch,int tick)const{auto copy=*this;copy.privateStamp_=std::pair{epoch,tick};return copy;}
    APlant WithHpMax(std::optional<int> hp)const{
        auto copy=*this;copy.maxHp_=hp;return copy;
    }
};
class AZombie {
public:
    // Original-style local fields, not transformed effective rectangles.
    // Separate capability, with the same stale-observation contract as animation.
    struct OriginalExtra {
        std::optional<int> hurtHeight,bulletOrdinate,attackOrdinate;
        bool isEat=false;
        long long epoch=-1;int tick=-1;
        void RequireCurrent()const{if(!AvZNext::Detail::isCurrentObservation(epoch,tick))throw std::logic_error("stale original zombie extra");}
        static int Known(const std::optional<int>& value){if(!value)throw std::logic_error("native original zombie extra unavailable");return *value;}
        int HurtHeight()const{RequireCurrent();return Known(hurtHeight);}
        int BulletOrdinate()const{RequireCurrent();return Known(bulletOrdinate);}
        int AttackOrdinate()const{RequireCurrent();return Known(attackOrdinate);}
        bool IsEat()const{RequireCurrent();return isEat;}
    };
    struct HorizontalGeometry {
        int attackAbscissa,attackWidth,bulletAbscissa,hurtWidth;
        int effectiveAttackLeft,effectiveAttackWidth,effectiveHurtLeft,effectiveHurtWidth;
    };
private:
    int id_,type_,row_,hp_;float x_;
    int originalXOffset_=0;
    int age_,slow_,freeze_,fixation_;
    float y_=-1,rate_=-1;int state_=-1,stateCountdown_=-1;
    long long stateEpoch_=-1;int stateTick_=-1;
    std::optional<HorizontalGeometry> geometry_;
    std::optional<OriginalExtra> originalExtra_;
    const OriginalExtra& originalExtra()const{if(!originalExtra_)throw std::logic_error("native original zombie extra unavailable");return *originalExtra_;}
    std::optional<int> oneHp_,twoHp_;
    bool capturedAlive_=false;long long aliveEpoch_=-1;int aliveTick_=-1;
    bool nativePrivate_=false,privateYKnown_=false;
    int privateFromWave_=-1;float privateSpeed_=0;
    void requireCapturedAlive()const{if(!capturedAlive_||!AvZNext::Detail::isCurrentObservation(aliveEpoch_,aliveTick_))throw std::logic_error("current visible alive status unavailable or stale");}
    const HorizontalGeometry& geometry()const{
        if(!geometry_)throw std::runtime_error("zombie geometry unavailable");
        return *geometry_;
    }
    static int observed(int value){if(value<0)throw std::runtime_error("zombie timer unavailable");return value;}
public:
    AZombie(int id,int type,int row,float x,int hp,int age=-1,int slow=-1,int freeze=-1,int fixation=-1):
        id_(id),type_(type),row_(row),hp_(hp),x_(x),age_(age),slow_(slow),freeze_(freeze),fixation_(fixation){}
    AZombie(const AZombie&)=default;AZombie& operator=(const AZombie&)=delete;
    // Used only to construct a new immutable observation from its validated wire row.
    AZombie(const AZombie& base,float y,int state,int countdown,float rate,long long epoch,int tick):AZombie(base){
        y_=y;state_=state;stateCountdown_=countdown;rate_=rate;stateEpoch_=epoch;stateTick_=tick;
    }
    int Id()const{return id_;} int Type()const{return type_;} int Row()const{return row_;}
    float NativeBoardAbscissa()const{return x_;}
    float Abscissa()const{return x_-originalXOffset_;} int Hp()const{return hp_;}
    AZombie WithOriginalLawnOffset(int offset)const{auto copy=*this;copy.originalXOffset_=offset;return copy;}
    // Exact observed native helm/shield health, not a type-based guess or
    // writable original memory reference. Missing/detached values fail closed.
    bool HasOneHp()const noexcept{return oneHp_.has_value();}
    bool HasTwoHp()const noexcept{return twoHp_.has_value();}
    int OneHp()const{if(!oneHp_)throw std::runtime_error("visible helm health unavailable");return *oneHp_;}
    int TwoHp()const{if(!twoHp_)throw std::runtime_error("visible shield health unavailable");return *twoHp_;}
    AZombie WithArmor(std::optional<int> one,std::optional<int> two)const{
        auto copy=*this;copy.oneHp_=one;copy.twoHp_=two;return copy;
    }
    int ExistTime()const{return observed(age_);}
    int SlowCountdown()const{return observed(slow_);}
    int FreezeCountdown()const{return observed(freeze_);}
    int FixationCountdown()const{return observed(fixation_);}
    float Ordinate()const{
        if(nativePrivate_){if(!privateYKnown_||!std::isfinite(y_))throw std::runtime_error("native private ordinate unavailable");return y_;}
        if(!std::isfinite(y_)||y_<0||y_>=600)throw std::runtime_error("zombie ordinate unavailable");
        return y_;
    }
    int State()const{
        if(state_<0)throw std::runtime_error("zombie state unavailable");
        return state_;
    }
    int StateCountdown()const{
        if(stateCountdown_<0)throw std::runtime_error("visible state countdown unavailable");
        return stateCountdown_;
    }
    bool IsHammering()const{return State()==70;}
    AAnimation AnimationPtr()const {
        if(rate_<0)throw std::runtime_error("visible animation unavailable");
        return AAnimation(rate_,stateEpoch_,stateTick_);
    }
    bool HasHorizontalGeometry()const noexcept{return geometry_.has_value();}
    // Original 241030 names are local offsets and widths, not world X.
    // Read-only copies: cannot be assigned to native process memory.
    int AttackAbscissa()const{return geometry().attackAbscissa;}
    int AttackWidth()const{return geometry().attackWidth;} // safe NEXT extension, not original MRef
    int BulletAbscissa()const{return geometry().bulletAbscissa;}
    int HurtWidth()const{return geometry().hurtWidth;}
    int HurtHeight()const{return originalExtra().HurtHeight();}
    int BulletOrdinate()const{return originalExtra().BulletOrdinate();}
    int AttackOrdinate()const{return originalExtra().AttackOrdinate();}
    bool IsEat()const{return originalExtra().IsEat();}
    AZombie WithOriginalExtra(std::optional<OriginalExtra> value)const{auto copy=*this;copy.originalExtra_=std::move(value);return copy;}
    // Actual NEXT engine effective X intervals, including walking direction
    // and jump-specific attack rectangle. Do not add Abscissa() again.
    int EffectiveAttackLeft()const{return geometry().effectiveAttackLeft-originalXOffset_;}
    int EffectiveAttackWidth()const{return geometry().effectiveAttackWidth;}
    int EffectiveHurtLeft()const{return geometry().effectiveHurtLeft-originalXOffset_;}
    int EffectiveHurtWidth()const{return geometry().effectiveHurtWidth;}
    AZombie WithGeometry(std::optional<HorizontalGeometry> observed)const{
        auto copy=*this;copy.geometry_=observed;return copy;
    }
    // The native projection excludes dead/dying, off-board and hidden
    // entities. These values describe the captured immutable live row;
    // never infer current existence from an old snapshot.
    AZombie WithCapturedAlive(long long epoch,int tick)const{
        if(epoch<0||tick<0||hp_<=0||!std::isfinite(x_)||x_<0||x_>=800)throw std::invalid_argument("invalid visible-live row");
        auto copy=*this;copy.capturedAlive_=true;copy.aliveEpoch_=epoch;copy.aliveTick_=tick;return copy;
    }
    // For explicit private compatibility snapshots only; native read has
    // already excluded dead/dying rows, including those outside ordinary view.
    AZombie WithPrivateCapturedAlive(long long epoch,int tick,bool yKnown,int fromWave,float speed)const{
        if(epoch<0||tick<0||hp_<=0||!std::isfinite(x_)||fromWave<0||!std::isfinite(speed)||(yKnown&&!std::isfinite(y_)))throw std::invalid_argument("invalid private-live row");
        auto copy=*this;copy.capturedAlive_=true;copy.aliveEpoch_=epoch;copy.aliveTick_=tick;
        copy.nativePrivate_=true;copy.privateYKnown_=yKnown;copy.privateFromWave_=fromWave;copy.privateSpeed_=speed;return copy;
    }
    int AtWave()const{if(!nativePrivate_)throw std::logic_error("native private zombie wave unavailable");return privateFromWave_;}
    float Speed()const{if(!nativePrivate_)throw std::logic_error("native private zombie speed unavailable");return privateSpeed_;}
    bool IsExist()const{requireCapturedAlive();return true;}
    bool IsDead()const{requireCapturedAlive();return false;}
    bool IsDisappeared()const{requireCapturedAlive();return false;}
    const AZombie* operator->()const noexcept{return this;}
    // No raw Index, arbitrary private phase clocks or game animation pointers.
    // Old FRAME records never fabricate zero.
};
// Ordinary observable place-item subset. Raw original IDs and private
// object fields are intentionally not exposed.
namespace APlaceItemType {
inline constexpr int CRATER=2;
inline constexpr int LADDER=3;
}
// Current-frame read-only observation; Id() is a NEXT object identity, not a native pool slot.
class AItem {
    int id_,type_;float x_,y_;long long epoch_;int tick_;
    void current()const{if(!AvZNext::Detail::isCurrentObservation(epoch_,tick_))throw std::logic_error("stale item observation");}
public:
    AItem(int id,int type,float x,float y,long long epoch,int tick):id_(id),type_(type),x_(x),y_(y),epoch_(epoch),tick_(tick){}
    AItem WithOriginalLawnOffset(int off)const{return AItem(id_,type_,x_-off,y_,epoch_,tick_);}
    int Id()const{current();return id_;} int Type()const{current();return type_;}
    float Abscissa()const{current();return x_;} float Ordinate()const{current();return y_;}
    bool IsDisappeared()const{current();return false;} bool IsCollected()const{current();return false;}
};
class APlaceItem {
    int type_,row_,col_,value_;
public:
    APlaceItem(int type,int row,int col,int value):type_(type),row_(row),col_(col),value_(value){}
    APlaceItem(const APlaceItem&)=default; APlaceItem& operator=(const APlaceItem&)=delete;
    int Type()const{return type_;} int Row()const{return row_;} int Col()const{return col_;}
    int Value()const {
        if(type_!=APlaceItemType::CRATER||value_<0)throw std::runtime_error("place-item value unavailable");
        return value_;
    }
};
class ASeed;
namespace AvZNext::Detail {
const ASeed& liveSeedSlot(int slot,int expectedCard);
ASeed* borrowSeedSlot(int slot,int expectedCard,long long epoch,int tick);
}
class ASeed {
    int slot_,type_,cooldown_;bool ready_;
    std::optional<bool> active_;
    std::optional<int> initial_,elapsed_,cost_,baseRecharge_;
    bool borrowed_=false;
    const ASeed& observation()const{return borrowed_?AvZNext::Detail::liveSeedSlot(slot_,type_):*this;}
    friend struct AvZNext::Detail::Runtime;
public:
    ASeed(int slot,int type,bool ready,int cd,std::optional<bool> active={},
          std::optional<int> initial={},std::optional<int> elapsed={})
        :slot_(slot),type_(type),cooldown_(cd),ready_(ready),active_(active),initial_(initial),elapsed_(elapsed){}
    ASeed(const ASeed& rhs):ASeed(rhs.observation().slot_,rhs.observation().type_,rhs.observation().ready_,
        rhs.observation().cooldown_,rhs.observation().active_,rhs.observation().initial_,rhs.observation().elapsed_){
        cost_=rhs.observation().cost_;baseRecharge_=rhs.observation().baseRecharge_;
    }
    ASeed& operator=(const ASeed& rhs){
        if(this==&rhs)return *this;
        if(borrowed_)throw std::logic_error("borrowed native seed observation cannot be assigned");
        const auto& value=rhs.observation();
        slot_=value.slot_;type_=value.type_;cooldown_=value.cooldown_;ready_=value.ready_;
        active_=value.active_;initial_=value.initial_;elapsed_=value.elapsed_;cost_=value.cost_;baseRecharge_=value.baseRecharge_;return *this;
    }
    int Index()const{return slot_;}
    const ASeed* operator->()const noexcept{return this;} // source-compatible value arrow
    int Type()const{int t=observation().type_;return t>=49?AIMITATOR:t;}
    int ImitatorType()const{int t=observation().type_;return t>=49?t-49:-1;}
    int CardType()const{return observation().type_;}
    int RemainingCooldown()const{return observation().cooldown_;}
    std::optional<int> ObservedCost()const{return observation().cost_;}
    ASeed WithCost(std::optional<int> v)const{auto copy=observation();copy.cost_=v;return copy;}
    std::optional<int> ObservedBaseRecharge()const{return observation().baseRecharge_;}
    ASeed WithBaseRecharge(std::optional<int> v)const{auto copy=observation();copy.baseRecharge_=v;return copy;}
    // Ordinary clickable readiness and native active bit are distinct.
    bool CanPickUp()const{return observation().ready_;}
    bool HasCooldownFields()const{
        const auto& v=observation();return v.active_.has_value()&&v.initial_.has_value()&&v.elapsed_.has_value();
    }
    bool IsUsable()const{
        if(!HasCooldownFields())throw std::runtime_error("native seed active/cooldown fields unavailable");
        return *observation().active_;
    }
    int InitialCd()const{
        if(!HasCooldownFields())throw std::runtime_error("native seed initial cooldown unavailable");
        return *observation().initial_;
    }
    int Cd()const{
        if(!HasCooldownFields())throw std::runtime_error("native seed elapsed cooldown unavailable");
        return *observation().elapsed_;
    }
};
// An owned value for existing auto/indexing usage; explicit source assignment
// to ASeed* borrows a stable runtime-owned per-slot view, not the value's address.
// Each field re-resolves the current visible slot & card during active callbacks.
class ASeedArrayOffset: public ASeed {
    long long epoch_;int tick_;
public:
    ASeedArrayOffset(const ASeed& value,long long epoch,int tick):ASeed(value),epoch_(epoch),tick_(tick){}
    operator ASeed*()const{return AvZNext::Detail::borrowSeedSlot(Index(),CardType(),epoch_,tick_);}
};
// Owned, bounded read-only snapshot, not a native ASeed* layout. By-value
// indexing is safe even when the temporary SeedArray wrapper is destroyed.
class ASeedArray {
    std::array<std::optional<ASeed>,10> slots_;
    int size_=0;
    bool complete_=true;
    long long epoch_=-1;int tick_=-1;
public:
    ASeedArray()=default;
    explicit ASeedArray(const std::vector<ASeed>& seeds,long long epoch=-1,int tick=-1):epoch_(epoch),tick_(tick){
        if(seeds.size()>slots_.size())throw std::runtime_error("seed array bound");
        size_=static_cast<int>(seeds.size());
        for(const auto& seed:seeds){
            int i=seed.Index();
            if(i<0||i>=static_cast<int>(slots_.size())||slots_[i])
                throw std::runtime_error("invalid or duplicate seed slot");
            slots_[i]=seed;
            if(i>=size_)complete_=false;
        }
    }
    int Count()const{
        if(!complete_)throw std::runtime_error("seed slot count unavailable for sparse legacy frame");
        return size_;
    }
    // Lvalue arrays own their values: the original read-only
    // &seed_array[index] spelling is safe for the array's lifetime.
    // Rvalue wrappers still return values so no reference dangles.
    const ASeed& operator[](int index)const &{
        if(index<0||index>=Count())throw std::out_of_range("seed slot outside visible array");
        return *slots_[index];
    }
    ASeed operator[](int index)&&{return static_cast<const ASeedArray&>(*this)[index];}
    ASeed operator[](int index)const &&{return static_cast<const ASeedArray&>(*this)[index];}
    ASeedArrayOffset operator+(int index)const{return {(*this)[index],epoch_,tick_};}
    const ASeedArray* operator->()const noexcept{return this;}
};
// Explicit identity-bearing observation, never an original raw array slot.
// Only APlantArray::HandleAt on the negotiated compatibility view can create
// one. The observing callback's epoch and tick are part of its type contract.
class APlantArray;
class AMainObject;
namespace AvZNext {
class PlantObservationHandle {
    int identity_;long long epoch_;int tick_;
    PlantObservationHandle(int identity,long long epoch,int tick):identity_(identity),epoch_(epoch),tick_(tick){}
    friend class ::APlantArray;
public:
    int Id()const noexcept{return identity_;}
    long long Epoch()const noexcept{return epoch_;}
    int Tick()const noexcept{return tick_;}
};
}
// Owned public plant snapshot; indices are the visible frame order and match
// AGetPlantIndex/Indices from THAT frame. Original compatibility arrays are
// additionally stamped so an old captured array cannot masquerade as live.
class APlantArray {
    std::vector<APlant> values_;
    std::optional<std::pair<long long,int>> originalStamp_;
    void requireCurrentOriginalView()const{
        if(originalStamp_&&!AvZNext::Detail::isCurrentObservation(originalStamp_->first,originalStamp_->second))
            throw std::logic_error("stale original plant array observation");
    }
    friend class AMainObject;
    APlantArray(const std::vector<APlant>& values,long long epoch,int tick):values_(values),originalStamp_(std::pair{epoch,tick}){
        requireCurrentOriginalView();
    }
public:
    explicit APlantArray(const std::vector<APlant>& values):values_(values){}
    int Count()const{requireCurrentOriginalView();return static_cast<int>(values_.size());}
    APlant operator[](int index)const{
        if(index<0||index>=Count()){requireCurrentOriginalView();throw std::out_of_range("plant observation index");}
        return values_[static_cast<std::size_t>(index)];
    }
    AvZNext::PlantObservationHandle HandleAt(int index)const{
        if(!originalStamp_)throw std::logic_error("plant handle requires original lookup profile");
        auto p=(*this)[index];return AvZNext::PlantObservationHandle(p.Id(),originalStamp_->first,originalStamp_->second);
    }
};
// Dense current visible snapshot, not original native process array slots.
// In fog the native protocol intentionally does not disclose a complete enemy
// array. Count() then rejects rather than treating unseen enemies as absent.
class AZombieArray {
    std::vector<AZombie> values_;
    bool complete_;
public:
    AZombieArray(const std::vector<AZombie>& values,bool complete):values_(values),complete_(complete){}
    AZombieArray(const AZombieArray&)=default;
    AZombieArray(AZombieArray&&)noexcept=default;
    AZombieArray& operator=(AZombieArray other)noexcept{values_.swap(other.values_);complete_=other.complete_;return *this;}
    int VisibleCount()const noexcept{return static_cast<int>(values_.size());}
    // Complete visible projection, not total native/offscreen entities.
    bool Complete()const noexcept{return complete_;}
    int Count()const{if(!complete_)throw std::logic_error("complete zombie array unavailable in hidden frame");return VisibleCount();}
    AZombie operator[](int index)const{
        if(index<0||index>=VisibleCount())throw std::out_of_range("visible zombie observation index");
        return values_[static_cast<std::size_t>(index)];
    }
    AZombie operator+(int index)const{return (*this)[index];}
    std::optional<AZombie> FindById(int identity)const{
        for(const auto& z:values_)if(z.Id()==identity)return z;
        return std::nullopt;
    }
};
class AMainObject {
    int sun_=0,tick_=0,scene_=-1,rows_=0,wave_=0;bool hidden_=false;
    ASeedArray seeds_;
public:
    AMainObject()=default;
    AMainObject(int sun,int tick,int scene,int rows,bool hidden,ASeedArray seeds={},int wave=0)
        :sun_(sun),tick_(tick),scene_(scene),rows_(rows),wave_(wave),hidden_(hidden),seeds_(std::move(seeds)){}
#ifdef PVZ_NEXT_STRICT_AUTHOR_LEGALITY
    int Sun()const;
#else
    int Sun()const{return sun_;}
#endif
    int GameClock()const{return tick_;} int Scene()const{return scene_;}
    int Rows()const{return rows_;} bool EnemiesHidden()const{return hidden_;}
    int Wave()const{return wave_;}
    int SurvivalRound()const;
#ifdef PVZ_NEXT_STRICT_AUTHOR_FRESH_SEEDCD
    ASeedArray SeedArray()const;
#else
    ASeedArray SeedArray()const{return seeds_;}
#endif
    APlantArray PlantArray()const;
    AZombieArray ZombieArray()const;
    int ZombieTotal()const;
    int ZombieCount()const{return ZombieTotal();}
    AvZNext::ZombieTypePreview ZombieTypeList()const;
    // Explicit private compatibility profile only; no pointer or writable reference.
    int RefreshCountdown()const;
    AvZNext::PrivateZombieWavePlan ZombieList()const;
};
namespace AvZNext {
struct Receipt {long long id;std::string result;int observedTick;std::optional<int> plantIdentity=std::nullopt;};
struct ObservedPlantEffect {long long sequence;int identity,type,row,col,tick;};
struct OriginalHudMap {int boardX,boardY;float boardScale;int canvasWidth,canvasHeight,screenWidth,screenHeight;float screenScale;int screenX,screenY;};
struct ObservedGridCooldown {
    int ice,crater;
    int Remaining()const noexcept{return std::max(ice,crater);}
};
struct PrivatePlantObservation {int id,type,row,col,hp,recentlyEaten;};
struct PrivateZombieObservation {
    int id,type,row,hp,maxHp,age,fromWave;float x,speed;
    int oneHp=-1,twoHp=-1;
    struct Details {
        int state=-1,countdown=-1,slow=-1,freeze=-1,fixation=-1;
        bool yKnown=false;float y=0.f,rate=-1.f;
        std::optional<AZombie::HorizontalGeometry> geometry;
        long long epoch=-1;int tick=-1;
    };
    std::optional<Details> details=std::nullopt;
    std::optional<AZombie::OriginalExtra> originalExtra=std::nullopt;
    int originalXOffset=0;
private:
    const AZombie::OriginalExtra& extra()const{if(!originalExtra)throw std::logic_error("native original zombie extra unavailable");return *originalExtra;}
    const Details& detail()const{if(!details)throw std::logic_error("native private zombie details unavailable");return *details;}
    static int known(int value){if(value<0)throw std::logic_error("native private zombie field unavailable");return value;}
    const AZombie::HorizontalGeometry& geometry()const{if(!detail().geometry)throw std::logic_error("native private zombie geometry unavailable");return *detail().geometry;}
public:
#ifdef PVZ_NEXT_STRICT_AUTHOR_FORECAST
    // Opaque per-frame key for the one upstream auto-typed query. Not a public
    // integer slot API and never a process address; reject stale input on use.
    struct ForecastKey{long long epoch;int tick,identity;};
    ForecastKey Index()const{const auto& v=detail();return {v.epoch,v.tick,id};}
#endif
    bool HasDetails()const noexcept{return details.has_value();}
    int State()const{return known(detail().state);}
    int StateCountdown()const{return known(detail().countdown);}
    int SlowCountdown()const{return known(detail().slow);}
    int FreezeCountdown()const{return known(detail().freeze);}
    int FixationCountdown()const{return known(detail().fixation);}
    float Ordinate()const{if(!detail().yKnown)throw std::logic_error("native private ordinate unavailable");return detail().y;}
    AAnimation AnimationPtr()const{const auto& d=detail();if(d.rate<0)throw std::logic_error("native private animation unavailable");return AAnimation(d.rate,d.epoch,d.tick);}
    int AttackAbscissa()const{return geometry().attackAbscissa;}
    int AttackWidth()const{return geometry().attackWidth;}
    int BulletAbscissa()const{return geometry().bulletAbscissa;}
    int HurtWidth()const{return geometry().hurtWidth;}
    int HurtHeight()const{return extra().HurtHeight();}
    int BulletOrdinate()const{return extra().BulletOrdinate();}
    int AttackOrdinate()const{return extra().AttackOrdinate();}
    bool IsEat()const{return extra().IsEat();}
    int EffectiveAttackLeft()const{return geometry().effectiveAttackLeft-originalXOffset;}
    int EffectiveAttackWidth()const{return geometry().effectiveAttackWidth;}
    int EffectiveHurtLeft()const{return geometry().effectiveHurtLeft-originalXOffset;}
    int EffectiveHurtWidth()const{return geometry().effectiveHurtWidth;}
    int OneHp()const{if(oneHp<0)throw std::runtime_error("native private helmet health unavailable");return oneHp;}
    int TwoHp()const{if(twoHp<0)throw std::runtime_error("native private shield health unavailable");return twoHp;}
    int Id()const noexcept{return id;} int Type()const noexcept{return type;} int Row()const noexcept{return row;}
    int Hp()const noexcept{return hp;} int HpMax()const noexcept{return maxHp;} int ExistTime()const noexcept{return age;}
    int AtWave()const noexcept{return fromWave;}
    float NativeBoardAbscissa()const noexcept{return x;}
    float Abscissa()const noexcept{return x-originalXOffset;} float NativeRelativeSpeed()const noexcept{return speed;}
    bool IsDead()const noexcept{return false;} bool IsDisappeared()const noexcept{return false;}
};
namespace Detail {
struct Frame {
    long long epoch=0;int tick=0,wave=0,anchor=-1,lead=-1;
    AMainObject main;
    std::vector<ASeed> seeds;std::vector<APlant> plants;std::vector<AZombie> zombies;
    std::vector<Receipt> acks;
    bool cardProofAvailable=false;
    bool boardKeysAvailable=false,boardMouseAvailable=false;std::set<int> boardKeys;std::map<int,std::pair<int,int>> boardMouse;
    bool plantEffectsAvailable=false;std::vector<ObservedPlantEffect> plantEffects;
    bool survivalRoundAvailable=false;std::optional<int> survivalRound;
    bool privateEntitiesAvailable=false;
    bool originalZombieExtrasAvailable=false;
    bool originalPlantLookup=false;
    bool originalFullPlantView=false;
    std::vector<APlant> originalFullPlants;
    std::vector<APlant>& ScriptPlants(){return originalFullPlantView?originalFullPlants:plants;}
    std::vector<std::size_t> originalPlantOrder; // indices into existing public plants, native list order
    std::set<std::pair<int,int>> originalPlantUnavailableCells; // authorized native rows absent from the public view
    bool originalFullZombieView=false;
    std::vector<AZombie> originalFullZombies;
    std::vector<AZombie>& ScriptZombies(){return originalFullZombieView?originalFullZombies:zombies;}
    bool ScriptZombiesComplete()const{return originalFullZombieView||!main.EnemiesHidden();}
    std::vector<PrivatePlantObservation> privatePlants;
    std::vector<PrivateZombieObservation> privateZombies;
    std::optional<int> privateRefresh;
    std::vector<std::uint32_t> privateWavePlan;
    bool cobReadyAvailable=false,cobCooldownAvailable=false,cobStateAvailable=false,cobStateCountdownAvailable=false,seedCostAvailable=false,seedBaseAvailable=false;
    bool dropsAvailable=false;std::vector<AItem> items;
    bool placeItemsAvailable=false;std::vector<APlaceItem> placeItems;
    std::map<int,std::string> plantReject;
    std::array<std::optional<ObservedGridCooldown>,54> gridCooldown{};
    std::array<std::optional<std::pair<int,int>>,54> gridCenters{};
    // A distinct explicit profile, not a substitute for public visibility.
    bool originalFullGridAvailable=false;
    std::array<std::optional<std::pair<int,int>>,54> originalFullGridCenters{};
    std::optional<int> originalLawnOffset;
    std::optional<OriginalHudMap> originalHudMap;
};
struct Wait {
    enum Kind{FramePredicate,ExactTime} kind=FramePredicate;
    std::function<bool()> predicate;
    ATime time;
};
}
}
struct ACoroutine {
    struct promise_type {
        std::optional<AvZNext::Detail::Wait> wait;
        std::exception_ptr failure;
        ACoroutine get_return_object(){return ACoroutine(std::coroutine_handle<promise_type>::from_promise(*this));}
        std::suspend_always initial_suspend()const noexcept{return {};}
        std::suspend_always final_suspend()const noexcept{return {};}
        void return_void()const noexcept{}
        void unhandled_exception() noexcept{failure=std::current_exception();}
        struct Awaiter {
            AvZNext::Detail::Wait spec;
            bool await_ready()const;
            void await_suspend(std::coroutine_handle<promise_type> h){h.promise().wait=std::move(spec);}
            void await_resume()const noexcept{}
        };
        Awaiter await_transform(const ATime& t){return {{AvZNext::Detail::Wait::ExactTime,{},t}};}
        Awaiter await_transform(int delay);
        template<class F> requires std::is_invocable_r_v<bool,F>
        Awaiter await_transform(F&& f){return {{AvZNext::Detail::Wait::FramePredicate,std::function<bool()>(std::forward<F>(f)),{}}};}
    };
    using Handle=std::coroutine_handle<promise_type>;
    Handle handle{};
    explicit ACoroutine(Handle h):handle(h){}
    ACoroutine(ACoroutine&& other)noexcept:handle(std::exchange(other.handle,{})){}
    ACoroutine& operator=(ACoroutine&& other)noexcept{
        if(this!=&other){if(handle)handle.destroy();handle=std::exchange(other.handle,{});}return *this;
    }
    ACoroutine(const ACoroutine&)=delete;ACoroutine& operator=(const ACoroutine&)=delete;
    ~ACoroutine(){if(handle)handle.destroy();}
};
namespace AvZNext {namespace Detail {
struct Connection {
    bool stopped=false,paused=false;
    int priority=0;
    std::optional<ATime> time;
    std::function<bool()> predicate;
    std::function<void()> invoke;
};
struct Task {
    // Owner must outlive the coroutine frame, including any captured lambda this pointer.
    std::shared_ptr<void> owner;
    ACoroutine coroutine;
    long long notBeforeFrame;
    // Owning tick runners cancel suspended coroutine work when stopped.
    // Plain ACoLaunch/AConnect continue to be independent session work.
    std::weak_ptr<Connection> runner;
    bool runnerScoped=false;
    bool canceled()const{auto c=runner.lock();return runnerScoped&&(!c||c->stopped);}
};
struct Runtime {
    std::optional<Frame> current;
    std::array<std::unique_ptr<ASeed>,10> borrowedSeeds;
    std::map<int,int> anchors;
    std::vector<std::shared_ptr<Connection>> connections;
    std::vector<std::shared_ptr<Task>> tasks;
    std::set<long long> pending;
    std::map<long long,Receipt> receipts;
    // The public frame remains an observation, not a speculative updated
    // board. Ordinary automatic maintenance nevertheless must not schedule
    // another spend/placement on top of a still unresolved earlier request.
    // These are bounded reservations of real emitted actions, retired on
    // the next fresh native frame after their terminal acknowledgement.
    struct MaintenanceIntent {
        long long request,frame;
        int slot=-1;
        std::optional<int> cost;
        bool spends=false;
        std::vector<AGrid> cells;
    };
    std::vector<MaintenanceIntent> maintenanceIntents;
    void rememberMaintenanceCard(int raw,const std::vector<AGrid>& cells,long long request){
        requireFrame();
        int slot=-1;std::optional<int> cost;
        for(const auto& seed:current->seeds){
            const int named=seed.CardType();
            if((raw>=101&&raw<=110&&seed.Index()==raw-101)||
               (raw>=0&&raw<=87&&named>=0&&raw==(named>=49?named-1:named))){
                slot=seed.Index();cost=seed.ObservedCost();break;
            }
        }
        maintenanceIntents.push_back({request,frameSerial,slot,cost,true,cells});
    }
    void rememberMaintenanceTouch(AGrid g,long long request){
        maintenanceIntents.push_back({request,frameSerial,-1,{},false,{g}});
    }
    bool maintenanceSlotReserved(int slot)const{
        return std::any_of(maintenanceIntents.begin(),maintenanceIntents.end(),
            [slot](const auto& a){return a.spends&&a.slot==slot;});
    }
    bool maintenanceCellReserved(AGrid g)const{
        return std::any_of(maintenanceIntents.begin(),maintenanceIntents.end(),[g](const auto& a){
            return std::find(a.cells.begin(),a.cells.end(),g)!=a.cells.end();});
    }
    bool maintenanceBudget(const std::vector<const ASeed*>& seeds)const{
        long long spent=0;bool unknown=false,prior=false;
        for(const auto& a:maintenanceIntents)if(a.spends){
            prior=true;if(a.cost)spent+=*a.cost;else unknown=true;
        }
        for(const auto* seed:seeds){
            if(!seed||maintenanceSlotReserved(seed->Index()))return false;
            if(auto cost=seed->ObservedCost())spent+=*cost;else unknown=true;
        }
        // Without negotiated native prices, individual native readiness
        // remains authoritative. Never speculate a second simultaneous
        // spend when a preceding spend or its price is unobserved.
        if(unknown&&prior)return false;
        return spent<=current->main.Sun();
    }
    bool runningCallback=false,stop=false,started=false,enteredFight=false,finishedFight=false;
    long long serial=0,frameSerial=0;
    int issued=0,misses=0,hudIssued=0;
    bool collectorDirty=false; int collectorState=2,collectorInterval=10,collectorMask=63;
    bool scriptPaceEnabled=false,paceDirty=false,skipPaceActive=false;int paceMilli=1000;
    bool heldRemovalEnabled=false;
    bool boardKeysEnabled=false,boardMouseEnabled=false,returnToMenuRequested=false,cardProofEnabled=false,confirmedCardEnabled=false;bool keyPressEnabled=false;std::set<int> subscribedBoardKeys,heldBoardKeys;int activeMouseKey=-1;
    int reloadCancelExpected=-1,reloadCancelKey=-1;
    bool plantEffectsEnabled=false;
    struct EffectIntent{int type,row,col,identity,tick;long long request,plantRequest;};
    std::vector<EffectIntent> effectIntents;
    // Separate, short-lived proof of a just-planted ordinary ash. Unlike the
    // same-frame intent, this ledger binds an actual owner identity only at
    // the first fresh observation following its terminal native card ACK.
    struct RecentAshPlacement {
        int type,row,col,tick,identity=-1;
        long long request;
        bool previouslyEmpty,examined=false,consumed=false;
        // Only an already registered identical original correction on this exact frame may coalesce.
        long long correctedEpoch=-1;
        int correctedCall=-1,correctedTarget=-1;
    };
    std::vector<RecentAshPlacement> recentAshPlacements;
    std::set<long long> effectVerifications;
    long long lastEffectSequence=0;
    static bool ashType(int type){return type==AICE_SHROOM||type==ADOOM_SHROOM||type==ACHERRY_BOMB||type==AJALAPENO;}
    void recordEffectCard(int raw,int row,int col,long long request){
        if(!plantEffectsEnabled)return;
        int type=raw;
        if(raw>=101&&raw<=110){
            auto it=std::find_if(current->seeds.begin(),current->seeds.end(),[&](const ASeed& s){return s.Index()==raw-101;});
            if(it==current->seeds.end())return;
            type=it->CardType();
        }
        if(ashType(type)){
            effectIntents.push_back({type,row,col,-1,current->tick,request,0});
            const bool empty=std::none_of(current->plants.begin(),current->plants.end(),[&](const APlant& p){
                return p.Type()==type&&p.Row()==row-1&&p.Col()==col-1;
            });
            recentAshPlacements.push_back({type,row,col,current->tick,-1,request,empty});
            return;
        }
        if(type!=ACOFFEE_BEAN)return;
        // A normal card + coffee may be dispatched on the same observed
        // native tick. Bind its real plant identity from the next frame.
        for(auto it=effectIntents.rbegin();it!=effectIntents.rend();++it){
            if(it->row==row&&it->col==col&&(it->type==AICE_SHROOM||it->type==ADOOM_SHROOM)&&it->identity<0&&it->plantRequest==0){
                it->plantRequest=it->request;it->request=request;return;
            }
        }
        // Or a currently observed, dormant real mushroom (normal click).
        for(const auto& p:current->plants)if(p.Row()==row-1&&p.Col()==col-1&&p.IsSleeping()&&
            (p.Type()==AICE_SHROOM||p.Type()==ADOOM_SHROOM)){
            effectIntents.push_back({p.Type(),row,col,p.Id(),current->tick,request,0});return;
        }
    }

    void observeRecentAshPlacements(const Frame& f){
        if(!plantEffectsEnabled)return;
        // V7.1 bounded diagnostic proof retention. Fresh registration remains <=3;
        // delayed legacy observation cannot turn this proof into a timer write.
#ifdef PVZ_NEXT_STRICT_AUTHOR_ASH
        std::erase_if(recentAshPlacements,[&](const auto& x){return f.tick-x.tick>120;});
#else
        std::erase_if(recentAshPlacements,[&](const auto& x){return f.tick-x.tick>3;});
#endif
        for(auto& x:recentAshPlacements){
            if(x.examined||f.tick<=x.tick)continue;
            x.examined=true;
            const auto ack=receipts.find(x.request);
            if(!x.previouslyEmpty||f.tick!=x.tick+1||ack==receipts.end()||
               ack->second.result!="planted"||ack->second.observedTick!=x.tick)continue;
            int match=0,id=-1;
            for(const auto& p:f.plants)if(p.Row()==x.row-1&&p.Col()==x.col-1&&p.Type()==x.type){
                ++match;
                if(p.Hp()>0&&!p.IsSleeping())id=p.Id();
            }
            if(match==1)x.identity=id;
        }
    }

    std::ostream* out=nullptr;
    std::shared_ptr<Connection> runningScope;
    std::function<void()> firstActiveScript;
    Runtime()=default;
    Runtime& operator=(Runtime&&)=default;
    ~Runtime(){tasks.clear();connections.clear();} // release coroutine guards while maps still live
#ifdef PVZ_NEXT_STRICT_AUTHOR_LEGALITY
    long long legalEpoch=-1,legalAfter=-1;int legalTick=-1,strictObservedSun=0;
    std::map<int,bool> strictReady;
    void refreshAuthorLegality(){
        requireFrame();
        if(issued==0 || (legalEpoch==current->epoch&&legalTick==current->tick&&legalAfter==serial))return;
        if(!out||stop||issued>16)throw std::logic_error("strict legality outside active bounded tick");
        *out<<"FRESH_LEGALITY "<<current->epoch<<' '<<current->tick<<' '<<serial<<'\n'<<std::flush;
        auto read=[](size_t max){std::string line;if(!std::getline(std::cin,line)||line.size()>max)throw std::runtime_error("missing or oversized fresh legality record");return std::istringstream(line);};
        auto h=read(120);std::string tag,junk;long long e,id;int t,ns,nr,sun;
        if(!(h>>tag>>e>>t>>id>>ns>>nr>>sun)||h>>junk||tag!="FRESH_LEGALITY_RESULT"||e!=current->epoch||t!=current->tick||id!=serial||
           sun<0||ns<0||ns>10||static_cast<size_t>(ns)!=current->seeds.size()||nr<0||nr>10)
            throw std::runtime_error("invalid fresh legality header");
        std::map<int,bool> ready;std::map<int,std::string> reject;std::set<int> expected;
#ifdef PVZ_NEXT_STRICT_AUTHOR_FRESH_SEEDCD
        std::vector<ASeed> freshSeeds;
#endif
        for(int n=0;n<ns;++n){auto row=read(64);int slot,card,value;
            #ifdef PVZ_NEXT_STRICT_AUTHOR_FRESH_SEEDCD
            int cooldown,active,initial,elapsed;
            if(!(row>>tag>>slot>>card>>value>>cooldown>>active>>initial>>elapsed)||row>>junk||tag!="FS"||
               cooldown<0||active<0||active>1||initial<0||initial>2147483646||elapsed<0||elapsed>initial||slot<0||slot>9||(value!=0&&value!=1)||!ready.emplace(slot,value!=0).second)
                throw std::runtime_error("missing/invalid native same-tick seed cooldown fields");
#else
            if(!(row>>tag>>slot>>card>>value)||row>>junk||tag!="FS"||slot<0||slot>9||(value!=0&&value!=1)||!ready.emplace(slot,value!=0).second)
                throw std::runtime_error("invalid fresh seed row");
#endif
            auto match=std::find_if(current->seeds.begin(),current->seeds.end(),[=](const ASeed& a){return a.Index()==slot&&a.CardType()==card;});
            if(match==current->seeds.end())throw std::runtime_error("changing deck in same held tick");
            if(card>=0)expected.insert(card>=49?card-49:card);
#ifdef PVZ_NEXT_STRICT_AUTHOR_FRESH_SEEDCD
            if(card<0)throw std::runtime_error("empty chosen card slot in complete author deck");
            freshSeeds.push_back(ASeed(slot,card,value!=0,cooldown,active!=0,initial,elapsed).WithCost(match->ObservedCost()).WithBaseRecharge(match->ObservedBaseRecharge()));
#endif
        }
        for(int n=0;n<nr;++n){auto row=read(80);int kind;std::string cells;
            if(!(row>>tag>>kind>>cells)||row>>junk||tag!="FR"||!expected.contains(kind)||cells.size()!=static_cast<size_t>(current->main.Rows()*9)||
               cells.find_first_not_of("0123456789ABCD?")!=std::string::npos||!reject.emplace(kind,std::move(cells)).second)
                throw std::runtime_error("invalid fresh placement row");
        }
        if(reject.size()!=expected.size())throw std::runtime_error("incomplete fresh placement table");
        #ifdef PVZ_NEXT_STRICT_AUTHOR_FRESH_SEEDCD
        current->seeds.swap(freshSeeds);
#endif
        strictReady=std::move(ready);current->plantReject.clear();
        for(auto& [kind,cells]:reject)current->plantReject.emplace(kind,std::move(cells));
        strictObservedSun=sun;legalEpoch=e;legalTick=t;legalAfter=id;
    }
#endif
    void requireFrame()const{
        if(!current||!runningCallback)throw std::logic_error("AvZ2 state/action requires an observed active frame callback");
    }
    ASeed* borrowSeed(int slot,int card,long long epoch,int tick){
        requireFrame();
        if(current->epoch!=epoch||current->tick!=tick||slot<0||slot>=static_cast<int>(borrowedSeeds.size()))
            throw std::logic_error("seed array offset is not from the current observation");
        const auto& value=liveSeedSlot(slot,card);
        auto& owner=borrowedSeeds[static_cast<std::size_t>(slot)];
        if(!owner){owner=std::make_unique<ASeed>(value);owner->borrowed_=true;}
        else if(owner->type_!=card)throw std::logic_error("borrowed fixed-deck slot identity changed");
        return owner.get();
    }
    int relative(int wave)const{
        requireFrame();const auto& f=*current;
        if(wave==f.wave+1&&f.lead>=0)return -f.lead;
        if(auto it=anchors.find(wave);it!=anchors.end())return f.tick-it->second;
        return INT_MIN; // Unknown/unobserved anchor.
    }
    enum class Status{Wait,Due,Missed};
    Status timeStatus(const ATime& t)const{
        if(t.observedDeadline) return current->tick>=*t.observedDeadline?Status::Due:Status::Wait;
        auto n=relative(t.wave);
        if(n==INT_MIN) return current->wave>t.wave?Status::Missed:Status::Wait;
        if(n==t.time)return Status::Due;
        return n>t.time?Status::Missed:Status::Wait;
    }
    void registerConnection(std::shared_ptr<Connection> c){
        // A stopped owner can be replaced without leaking connection slots.
        // A local phase snapshot keeps a running callback alive until it returns.
        std::erase_if(connections,[](const auto& old){return old->stopped;});
        if(stop||connections.size()>=256)throw std::runtime_error("connection limit or stopping");
        connections.push_back(std::move(c));
    }
    template<class F> decltype(auto) withScope(std::shared_ptr<Connection> scope,F&& fn){
        struct Restore {
            Runtime& runtime;
            std::shared_ptr<Connection> previous;
            ~Restore(){runtime.runningScope=std::move(previous);}
        } restore{*this,std::exchange(runningScope,std::move(scope))};
        return std::forward<F>(fn)();
    }
    void resumeTask(const std::shared_ptr<Task>& task){
        withScope(task->runner.lock(),[&]{
            task->coroutine.handle.resume();
            if(task->coroutine.handle.promise().failure)
                std::rethrow_exception(task->coroutine.handle.promise().failure);
        });
    }
#ifdef PVZ_NEXT_STRICT_AUTHOR_COROUTINE
    // Independent, ordered author awaits must not be merged by cell. Bound
    // simultaneous live frames and launch churn independently. Ordinary mode
    // remains unchanged. Fixed byte or instruction budgets are not implied.
    static constexpr std::size_t maxAuthorTasks=1024;
    static constexpr unsigned maxAuthorLaunchPerFrame=256;
    long long authorLaunchFrame=-1;unsigned authorFrameLaunches=0;
#endif
    template<class F> void launch(F&& f,std::shared_ptr<Connection> scope={}){
        if(!scope)scope=runningScope; // nested launches stay owned by the runner
        if(scope&&scope->stopped)return;
#ifdef PVZ_NEXT_STRICT_AUTHOR_COROUTINE
        if(stop)throw std::runtime_error("coroutine stopping");
        if(authorLaunchFrame!=frameSerial){authorLaunchFrame=frameSerial;authorFrameLaunches=0;}
        if(authorFrameLaunches>=maxAuthorLaunchPerFrame)throw std::runtime_error("bounded author coroutine launch rate");
        if(tasks.size()>=maxAuthorTasks){
            std::erase_if(tasks,[](const auto& t){return t->canceled()||!t->coroutine.handle||t->coroutine.handle.done();});
            if(tasks.size()>=maxAuthorTasks)throw std::runtime_error("bounded author live coroutine capacity");
        }
        ++authorFrameLaunches;
#else
        if(stop||tasks.size()>=128)throw std::runtime_error("coroutine limit or stopping");
#endif
        auto owner=std::make_shared<std::decay_t<F>>(std::forward<F>(f));
        auto co=withScope(scope,[&]{return (*owner)();});
        auto task=std::make_shared<Task>(Task{owner,std::move(co),frameSerial+1,scope,bool(scope)});
        tasks.push_back(task);
        // Launch in a real callback may run up to its first suspension in that same
        // observed frame. AScript registration never runs any coroutine body.
        if(runningCallback){
            resumeTask(task);
        }
    }
    void emitHud(const std::string& record){
        requireFrame();
        if(!scriptHudEnabled)throw std::logic_error("script HUD requires explicit host --script-hud");
        if(stop||hudIssued>=16)throw std::runtime_error("script HUD frame limit or stopping");
        ++hudIssued;*out<<"HUD "<<record<<'\n';
    }
    // Stable storage even for erroneous stale dereferences: every accessor checks
    // the observation lease. Bound the process-lifetime arena before dispatch.
    std::vector<std::unique_ptr<const APlant>> confirmedPlantViews;
    bool confirmedCard(int raw,int row,int col,const APlant** view=nullptr){
        if(view){*view=nullptr;if(confirmedPlantViews.size()>=4096)throw std::runtime_error("confirmed plant observation capacity");}
        requireFrame();
        if(!confirmedCardEnabled||plantEffectsEnabled||cardProofEnabled)
            throw std::logic_error("ConfirmedCard requires negotiated --confirmed-card --exact-sync, no card-proof/effect profile");
        if(stop||!out||issued>=16||pending.size()>=256||serial==LLONG_MAX)
            throw std::runtime_error("confirmed card limit or stopping");
        if(row<1||row>current->main.Rows()||col<1||col>9||
           !((raw>=0&&raw<=87)||(raw>=101&&raw<=110)))
            throw std::invalid_argument("invalid confirmed card grid or seed");
        const auto id=++serial;++issued;
        *out<<(view?"SYNC_PLANT ":"SYNC_CARD ")<<id<<' '<<raw<<' '<<row<<' '<<col<<'\n'<<std::flush;
        // Only the negotiated host can answer, after a terminal normal native
        // click ACK and held-tick verification. No local success prediction.
        std::string text,tag,result,extra;long long answerId;int tick;
        if(!std::getline(std::cin,text)||text.size()>192)
            throw std::runtime_error("missing or oversized confirmed card response");
        std::istringstream reply(text);
        if(!(reply>>tag>>answerId>>tick>>result)||tag!=(view?"SYNC_PLANT_RESULT":"SYNC_CARD_RESULT")||
           answerId!=id||tick!=current->tick||result.empty()||result.size()>64||
           result=="queued"||result=="pending"||
           !std::all_of(result.begin(),result.end(),[](unsigned char c){
               return (c>='0'&&c<='9')||(c>='A'&&c<='Z')||(c>='a'&&c<='z')||c==':'||c=='-';})||
           result=="none")
            throw std::runtime_error("invalid/mismatched confirmed native card response");
        std::optional<int> identity;
        if(view){
            std::string first;
            if(!(reply>>first))throw std::runtime_error("missing confirmed plant declaration");
            if(first!="none"){
                int pid,type,pr,pc,hp,asleep;
                std::istringstream token(first);
                if(result!="planted"||!(token>>pid)||token>>extra||pid<0||
                    !(reply>>type>>pr>>pc>>hp>>asleep)||type<0||type>48||pr!=row||pc!=col||
                    hp<=0||(asleep!=0&&asleep!=1)||reply>>extra)
                    throw std::runtime_error("invalid native confirmed plant view");
                if(raw<101&&type!=(raw>=48?48:raw))throw std::runtime_error("confirmed plant type mismatch");
                if(std::any_of(current->plants.begin(),current->plants.end(),[pid](const APlant& p){return p.Id()==pid;}))
                    throw std::runtime_error("confirmed plant already present in pre-action frame");
                auto p=APlant(pid,type,pr-1,pc-1,hp,asleep!=0).WithPrivateStamp(current->epoch,tick);
                confirmedPlantViews.push_back(std::make_unique<const APlant>(p));
                identity=pid;*view=confirmedPlantViews.back().get();
            }
        }
        if(reply>>extra||!receipts.emplace(id,Receipt{id,result,tick,identity}).second)
            throw std::runtime_error("invalid confirmed card trailer");
        while(receipts.size()>256)receipts.erase(receipts.begin());
        // A successful ordinary click may consume a transient card/plant.
        // This is exactly the terminal native result, not a pointer identity.
        if(result=="planted")rememberMaintenanceCard(raw,{{row,col}},id);
        return result=="planted";
    }
    struct HeldRemovalResult {
        std::string status;
        std::optional<long long> request;
        int type=-1,identity=-1;
        std::string result;
    };
    HeldRemovalResult heldRemoval(int row,int col,const std::vector<int>& priorities){
        requireFrame();
        if(!heldRemovalEnabled||confirmedCardEnabled||cardProofEnabled||plantEffectsEnabled)
            throw std::logic_error("held removal requires explicit private exact-sync profile");
        if(stop||!out||issued>=16||pending.size()>=256||serial==LLONG_MAX)
            throw std::runtime_error("held removal limit or stopping");
        if(row<1||row>current->main.Rows()||col<1||col>9||priorities.empty()||priorities.size()>32||
           std::any_of(priorities.begin(),priorities.end(),[](int t){return t<-1||t>47;}))
            throw std::invalid_argument("invalid held removal cell or priority");
        const auto candidate=serial+1;++issued; // no serial allocation until actual dispatch
        *out<<"SYNC_REMOVE "<<candidate<<' '<<row<<' '<<col<<' '<<priorities.size();
        for(int t:priorities)*out<<' '<<t;
        *out<<'\n'<<std::flush;
        std::string text,tag,status,value,extra;long long answer;int tick,type,identity;
        if(!std::getline(std::cin,text)||text.size()>192)throw std::runtime_error("missing held removal result");
        std::istringstream reply(text);
        if(!(reply>>tag>>answer>>tick>>status>>type>>identity>>value)||reply>>extra||tag!="SYNC_REMOVE_RESULT"||
           answer!=candidate||tick!=current->tick)throw std::runtime_error("invalid held removal result");
        if(status=="dispatched"){
            const auto priorityAllows=[&]{return std::find(priorities.begin(),priorities.end(),type)!=priorities.end()||
                (std::find(priorities.begin(),priorities.end(),-1)!=priorities.end()&&type!=APUMPKIN&&type!=AFLOWER_POT&&type!=ALILY_PAD&&type!=ACOFFEE_BEAN);};
            if(type<0||type>48||identity<0||!priorityAllows()||value.empty()||value.size()>64||value=="queued"||value=="pending"||value=="none"||
               !std::all_of(value.begin(),value.end(),[](unsigned char c){return (c>='0'&&c<='9')||(c>='A'&&c<='Z')||(c>='a'&&c<='z')||c==':'||c=='-';})||
               !receipts.emplace(candidate,Receipt{candidate,value,tick}).second)
                throw std::runtime_error("invalid held removal native acknowledgement");
            serial=candidate;while(receipts.size()>256)receipts.erase(receipts.begin());
            return {status,candidate,type,identity,value};
        }
        if(type!=-1||identity!=-1||value!="none"||
           !(status=="empty"||status=="prefix-failed"||status=="hidden"||status=="ambiguous"||status=="inactive"||status=="stale"||status=="capacity"))
            throw std::runtime_error("invalid held removal refusal");
        std::cerr<<"NEXT held removal not dispatched: "<<status<<" row "<<row<<" col "<<col<<'\n';
        return {status,std::nullopt,-1,-1,{}};
    }
    void emit(const std::string& verb,int row,int col,int type=-1){
        requireFrame();
        if(stop)throw std::runtime_error("script requested stop");
        if(row<1||row>current->main.Rows()||col<1||col>9)throw std::invalid_argument("invalid operation grid");
        if(issued>=16||pending.size()>=256||serial==LLONG_MAX)throw std::runtime_error("frame operation/pending limit");
        ++issued;pending.insert(++serial);
        if(verb=="card"){recordEffectCard(type,row,col,serial);rememberMaintenanceCard(type,{{row,col}},serial);}
        else if(verb=="shovel")rememberMaintenanceTouch({row,col},serial);
        *out<<"OP "<<serial<<' '<<verb;
        if(verb=="card")*out<<' '<<type<<' '<<row<<' '<<col;
        else{*out<<' '<<row<<' '<<col;if(type>=0)*out<<' '<<type;}
        *out<<'\n';
    }
    long long emitCoffee(AGrid cell,int plantType,int identity){
        requireFrame();
        if(stop||issued>=16||pending.size()>=256||serial==LLONG_MAX||cell.row<1||cell.row>current->main.Rows()||cell.col<1||cell.col>9||
           plantType<0||plantType>=48||identity<0)throw std::invalid_argument("invalid identity-bound coffee request");
        ++issued;pending.insert(++serial);
        rememberMaintenanceCard(35,{cell},serial);
        if(plantEffectsEnabled&&ashType(plantType))effectIntents.push_back({plantType,cell.row,cell.col,identity,current->tick,serial,0});
        *out<<"OP "<<serial<<" coffeeid "<<cell.row<<' '<<cell.col<<' '<<plantType<<' '<<identity<<'\n';
        return serial;
    }
    void emitScheduledCard(const ATime& t,int code,int row,int col){
        requireFrame();
        if(stop||issued>=16||pending.size()>=256||serial==LLONG_MAX)throw std::runtime_error("frame operation/pending limit or stopping");
        if(t.observedDeadline||t.wave<1||t.wave>999||t.time<-1800||t.time>30000||
           timeStatus(t)!=Status::Wait||row<1||row>current->main.Rows()||col<1||col>9||
           !((code>=0&&code<=87)||(code>=101&&code<=110)))
            throw std::invalid_argument("native timed card must target a future ordinary wave/grid");
        ++issued;pending.insert(++serial);
        *out<<"OP "<<serial<<" wavecard "<<t.wave<<' '<<t.time<<' '<<code<<' '<<row<<' '<<col<<'\n';
    }
    std::map<AGrid,long long> cobRequests;
    std::set<AGrid> repairingCobs; // owned by asynchronous repair coroutine RAII guards
    bool cobRequestPending(AGrid g)const{auto i=cobRequests.find(g);return i!=cobRequests.end()&&pending.count(i->second);}
    bool cobReserved(AGrid g)const{return cobRequestPending(g)||repairingCobs.count(g)!=0;}
    long long emitCob(AGrid g, int targetRow,int col100,bool recover,const std::optional<ATime>& t={}){
        requireFrame();
        if(!current->cobReadyAvailable)throw std::logic_error("cob projection unavailable; use --cobs");
        if(stop||issued>=16||pending.size()>=256||serial==LLONG_MAX)throw std::runtime_error("frame operation/pending limit or stopping");
        if(g.row<1||g.row>current->main.Rows()||g.col<1||g.col>8||targetRow<1||targetRow>current->main.Rows()||col100<50||col100>950)throw std::invalid_argument("invalid cannon grid or aim");
        if(cobReserved(g))throw std::logic_error("cannon already has a pending request");
        if(t&&(recover||t->observedDeadline||t->wave<1||t->wave>999||t->time<-1800||t->time>30000||timeStatus(*t)!=Status::Wait))throw std::invalid_argument("timed cannon requires future known legal wave");
        std::optional<int> recoverId;
        if(recover){
            for(const auto& p:current->plants)if(p.Type()==ACOB_CANNON&&p.Row()+1==g.row&&p.Col()+1==g.col&&p.ObservedCobReady()==false)recoverId=p.Id();
            if(!recoverId)throw std::logic_error("recovery requires current known cooling cannon identity");
        }
        ++issued;pending.insert(++serial);cobRequests[g]=serial;
        *out<<"OP "<<serial<<' '<<(t?"wavecob":recover?"rawrecover":"rawcob");
        if(t)*out<<' '<<t->wave<<' '<<t->time;
        *out<<' '<<g.row<<' '<<g.col<<' '<<targetRow<<' '<<col100;
        if(recoverId)*out<<' '<<*recoverId;
        *out<<'\n';
        return serial;
    }
    long long emitRoofCob(AGrid source,int targetRow,int col100,int delay,bool wait){
        requireFrame();
        if(!current->cobReadyAvailable||current->main.Scene()!=4)
            throw std::logic_error("roof cannon requires --cobs and ordinary roof scene");
        if(stop||issued>=16||pending.size()>=256||serial==LLONG_MAX)
            throw std::runtime_error("frame operation/pending limit or stopping");
        if(source.row<1||source.row>current->main.Rows()||source.col<1||source.col>8||
           targetRow<1||targetRow>current->main.Rows()||col100<50||col100>950||delay<1||delay>3000||current->tick>INT_MAX-delay)
            throw std::invalid_argument("invalid roof cannon timing, grid or aim");
        if(cobReserved(source))throw std::logic_error("cannon already has a pending request");
        std::optional<int> identity;
        for(const auto& p:current->plants)if(p.Type()==ACOB_CANNON&&p.Row()+1==source.row&&p.Col()+1==source.col&&p.ObservedCobReady().has_value())
            identity=p.Id();
        if(!identity)throw std::logic_error("roof cannon requires observed source");
        ++issued;pending.insert(++serial);cobRequests[source]=serial;
        *out<<"OP "<<serial<<' '<<(wait?"roofrecover":"roofcob")<<' '<<(current->tick+delay)<<' '
            <<source.row<<' '<<source.col<<' '<<targetRow<<' '<<col100<<' '<<*identity<<'\n';
        return serial;
    }
    long long emitPriorityShovel(int row,int col,int type,int identity){
        requireFrame();
        if(stop||issued>=16||pending.size()>=256||serial==LLONG_MAX||identity<0||
           row<1||row>current->main.Rows()||col<1||col>9||type<0||type>48)
            throw std::invalid_argument("invalid priority shovel request");
        ++issued;pending.insert(++serial);
        *out<<"OP "<<serial<<" shovel "<<row<<' '<<col<<' '<<type<<' '<<identity<<'\n';
        return serial;
    }
    long long emitCobShovel(AGrid source,int identity){
        requireFrame();
        if(stop||issued>=16||pending.size()>=256||serial==LLONG_MAX||identity<0||
           source.row<1||source.row>current->main.Rows()||source.col<1||source.col>8)
            throw std::invalid_argument("invalid safe shovel request");
        if(cobRequestPending(source))throw std::logic_error("cannot shovel a cannon with an unresolved shot");
        ++issued;pending.insert(++serial);
        *out<<"OP "<<serial<<" cobshovel "<<source.row<<' '<<source.col<<' '<<identity<<'\n';
        return serial;
    }
    void emitCardAlternatives(int code,const std::vector<AGrid>& cells){
        requireFrame();
        if(stop||issued>=16||pending.size()>=256||serial==LLONG_MAX)throw std::runtime_error("frame operation/pending limit or stopping");
        if(cells.empty()||cells.size()>24||!((code>=0&&code<=87)||(code>=101&&code<=110)))
            throw std::invalid_argument("invalid card alternative list or seed");
        std::set<std::pair<int,int>> seen;
        for(auto g:cells)if(g.row<1||g.row>current->main.Rows()||g.col<1||g.col>9||!seen.emplace(g.row,g.col).second)
            throw std::invalid_argument("invalid or repeated card alternative");
        ++issued;pending.insert(++serial);rememberMaintenanceCard(code,cells,serial);*out<<"OP "<<serial<<" cardany "<<code;
        for(auto g:cells)*out<<' '<<g.row<<' '<<g.col;
        *out<<'\n';
    }
    void emitCollector(){
        if(!collectorDirty||stop)return;
        if(issued>=16||pending.size()>=256||serial==LLONG_MAX)throw std::runtime_error("collector frame operation limit");
        ++issued;pending.insert(++serial);
        *out<<"OP "<<serial<<" collectcfg "<<(collectorState==2?1:0)<<' '<<collectorInterval<<' '<<collectorMask<<'\n';
        collectorDirty=false;
    }
    void finishFight(std::string reason,const std::vector<Receipt>& acks){
        if(!fightHooksEnabled||!enteredFight||finishedFight||runningCallback)
            throw std::runtime_error("unexpected fight exit");
        if(reason!="survival-transition"&&reason!="lost"&&reason!="completed"&&reason!="board-departed")
            throw std::runtime_error("invalid observed fight exit");
        for(const auto& a:acks){
            if(a.id<=0||!pending.erase(a.id)||a.observedTick<-1||a.result.empty()||
               a.result=="queued"||a.result=="pending"||
               (a.observedTick==-1&&(a.result=="planted"||a.result=="shoveled"||a.result=="fired")))
                throw std::runtime_error("invalid fight exit acknowledgement");
            receipts.emplace(a.id,a);
        }
        if(!pending.empty())throw std::runtime_error("fight exit with unresolved operations");
        if(!effectVerifications.empty())throw std::runtime_error("fight ended before actual plant effect verification");
        // No old frame is presented as current during exit hooks. Cancel
        // owned timers and coroutines before user cleanup observes the event.
        for(auto& c:connections)c->stopped=true;
        connections.clear();tasks.clear();current.reset();anchors.clear();maintenanceIntents.clear();
        finishedFight=true;observedExitReason=std::move(reason);
        inPrivateExitHook=true;
        try{dispatchHooks(HookEvent::ExitFight);}catch(...){inPrivateExitHook=false;terminalObservation.reset();throw;}
        inPrivateExitHook=false;terminalObservation.reset();
        stop=true;
    }
    void observe(Frame f,std::ostream& stream){
        if(finishedFight)throw std::runtime_error("frame after confirmed fight exit");
        if(current&&(f.epoch!=current->epoch||f.tick<current->tick))throw std::runtime_error("epoch changed or tick regressed");
        const bool fresh=!current||f.tick>current->tick;
        if(f.anchor>=0){
            if(f.anchor>f.tick||!f.wave)throw std::runtime_error("invalid frame anchor");
            auto [it,inserted]=anchors.emplace(f.wave,f.anchor);
            if(!inserted&&it->second!=f.anchor)throw std::runtime_error("changed wave anchor");
        }
        for(auto& a:f.acks){
            if(a.id<=0||!pending.erase(a.id)||a.observedTick < -1||a.observedTick>f.tick||
               (a.observedTick==-1&&(a.result=="planted"||a.result=="shoveled"||a.result=="fired"))||
               a.result=="pending"||a.result=="queued")throw std::runtime_error("unexpected or nonterminal acknowledgement");
            receipts.emplace(a.id,a);
        }
        while(receipts.size()>256)receipts.erase(receipts.begin());
        if(cardProofEnabled!=f.cardProofAvailable)throw std::runtime_error("card proof profile mismatch");
        if(plantEffectsEnabled&&!f.plantEffectsAvailable)throw std::runtime_error("actual plant effect profile omitted");
        if(!plantEffectsEnabled&&f.plantEffectsAvailable)throw std::runtime_error("unrequested plant effect profile");
        for(const auto& e:f.plantEffects){if(e.sequence!=lastEffectSequence+1)throw std::runtime_error("plant effect sequence gap");lastEffectSequence=e.sequence;}
        if(fresh)observeRecentAshPlacements(f);
        current=std::move(f);out=&stream;issued=0;hudIssued=0;effectIntents.clear();
        if(!fresh||stop)return;
        // An explicitly negotiated close key is consumed before all new actions.
        // Pending prior requests were reconciled above and are drained normally.
        if(reloadCancelKey>=0&&current->boardKeysAvailable&&current->boardKeys.contains(reloadCancelKey)){
            stream<<"RELOAD_CANCEL "<<reloadCancelKey<<'\n'<<std::flush;
            stop=true;return;
        }
        ++frameSerial;
        std::erase_if(maintenanceIntents,[this](const auto& a){return a.frame<frameSerial&&!pending.contains(a.request);});
        runningCallback=true;
        try {
            if(!enteredFight){
                enteredFight=true;
                if(firstActiveScript){auto start=std::move(firstActiveScript);start();}
                dispatchHooks(HookEvent::EnterFight);
            }
            if(!stop)dispatchHooks(HookEvent::BeforeTick);
            // 241030 semantics: the time queue precedes the ONLY_FIGHT queue;
            // no GLOBAL/AFTER_INJECT support is inferred from an observed frame.
            // A timed operation may start a runner ready for this frame's
            // subsequent battle phase. A runner registered during that battle
            // phase waits for the next fresh observation (deterministic snapshot).
            auto timed=connections;
            for(auto& c:timed){
                if(stop||c->stopped||c->paused||!c->time)continue;
                auto status=timeStatus(*c->time);
                if(status==Status::Missed){c->stopped=true;++misses;continue;}
                if(status==Status::Wait)continue;
                c->stopped=true;c->invoke();
            }
            auto battle=connections;
            std::stable_sort(battle.begin(),battle.end(),[](const auto& a,const auto& b){return a->priority<b->priority;});
            for(auto& c:battle){
                if(stop||c->stopped||c->paused||c->time)continue;
                if(c->predicate()&&!c->stopped&&!c->paused&&!stop)c->invoke();
            }
            auto coroutines=tasks;
            for(auto& t:coroutines){
                if(stop||t->canceled()||!t->coroutine.handle||t->coroutine.handle.done()||frameSerial<t->notBeforeFrame)continue;
                auto& promise=t->coroutine.handle.promise();
                if(promise.wait){
                    auto& w=*promise.wait;
                    if(w.kind==Wait::ExactTime){
                        auto status=timeStatus(w.time);
                        if(status==Status::Wait)continue;
                        if(status==Status::Missed){++misses;t->coroutine.handle.destroy();t->coroutine.handle={};continue;}
                    }else if(!withScope(t->runner.lock(),[&]{return w.predicate();}))continue;
                    if(stop||t->canceled())continue;
                    promise.wait.reset();
                }
                resumeTask(t);
                t->notBeforeFrame=frameSerial+1;
            }
            std::erase_if(connections,[](const auto& c){return c->stopped;});
            std::erase_if(tasks,[](const auto& t){return t->canceled()||!t->coroutine.handle||t->coroutine.handle.done();});
            if(!stop&&fightHooksEnabled){
                dispatchHooks(HookEvent::AfterTick);
                // The phase above may itself launch completed or cancel suspended
                // coroutines. Retire them before the next frame's launch limit.
                // Preserve the existing in-phase bound and pre-hook cleanup.
                std::erase_if(tasks,[](const auto& t){return t->canceled()||!t->coroutine.handle||t->coroutine.handle.done();});
            }
            emitCollector();
            runningCallback=false;
        }catch(...){runningCallback=false;throw;}
    }
};
// Adapter-owned cleanup only; no script object is copied or re-created.
inline void (*resetLegacyDefaults)()=nullptr;
inline Runtime runtime;
inline Runtime& r(){return runtime;}
inline const ASeed& liveSeedSlot(int slot,int expectedCard){
    auto& rt=r();rt.requireFrame();
#ifdef PVZ_NEXT_STRICT_AUTHOR_FRESH_SEEDCD
    rt.refreshAuthorLegality();
#endif
    for(const auto& value:rt.current->seeds)if(value.Index()==slot){
        if(value.CardType()!=expectedCard)throw std::logic_error("observed seed slot changed identity");
        return value;
    }
    throw std::logic_error("observed seed slot unavailable");
}
inline ASeed* borrowSeedSlot(int slot,int expectedCard,long long epoch,int tick){
    return r().borrowSeed(slot,expectedCard,epoch,tick);
}
inline std::string logObservedPlant(const APlant* value){
    if(!value)return "(null)";
    const auto& rt=r();
    if(rt.runningCallback&&rt.current){
        auto match=[value](const std::vector<APlant>& plants)->const APlant*{
            for(const auto& p:plants)if(&p==value)return &p;
            return nullptr;
        };
        const auto* p=match(rt.current->plants);
        if(!p&&rt.current->originalFullPlantView)p=match(rt.current->originalFullPlants);
        if(p)return "plant[id="+std::to_string(p->Id())+",row="+std::to_string(p->Row()+1)+",col="+std::to_string(p->Col()+1)+"]";
    }
    return "<unbound plant observation>";
}
inline bool isCurrentObservation(long long epoch,int tick){
    const auto& q=r();return q.runningCallback&&q.current&&q.current->epoch==epoch&&q.current->tick==tick;
}
}
inline const Receipt* Ack(long long id){auto it=Detail::r().receipts.find(id);return it==Detail::r().receipts.end()?nullptr:&it->second;}
// A value copied out of the current public frame, never a native address.
inline std::optional<APlant> ObservedCardPlant(long long id){
    auto& rt=Detail::r();rt.requireFrame();
    if(!rt.cardProofEnabled)throw std::logic_error("observed card identity requires --card-proof --exact-sync");
    const auto* ack=Ack(id);
    if(!ack||ack->result!="planted"||!ack->plantIdentity)return std::nullopt;
    for(const auto& p:rt.current->plants)if(p.Id()==*ack->plantIdentity)return p;
    return std::nullopt;
}
inline std::size_t Pending(){return Detail::r().pending.size();}
inline long long LastRequestId(){return Detail::r().serial;}
inline bool Hidden(){Detail::r().requireFrame();return Detail::r().current->main.EnemiesHidden();}
// 1-based native visible cell, not raw original IceTrail arrays. Missing,
// obscured or unsupported cells remain unknown rather than returning zero.
inline std::optional<ObservedGridCooldown> PublicGridCooldown(int row,int col){
    auto& r=Detail::r();r.requireFrame();
    if(row<1||row>r.current->main.Rows()||col<1||col>9)return std::nullopt;
    return r.current->gridCooldown[static_cast<std::size_t>((row-1)*9+col-1)];
}
inline std::optional<ObservedGridCooldown> PublicGridCooldown(AGrid cell){
    return PublicGridCooldown(cell.row,cell.col);
}
inline void RequestStop(){Detail::r().stop=true;}
// Returning is deferred until the worker has stopped and all ordinary
// requests have terminal acknowledgements; the original saver UI owns consent.
inline void RequestSafeMenuReturn(){
    auto& rt=Detail::r();rt.requireFrame();
    if(!Detail::menuReturnEnabled||!rt.pending.empty()||rt.issued!=0)
        throw std::logic_error("menu return requires --menu-return and no outstanding operations");
    rt.returnToMenuRequested=true;rt.stop=true;
}
inline int MissedTimes(){return Detail::r().misses;}
inline int RemainingCooldown(APlantType type){
    Detail::r().requireFrame();
    for(auto& s:Detail::r().current->seeds)if(type>=0&&s.CardType()==type)return s.RemainingCooldown();
    return -1;
}
}
namespace AvZNext {
namespace Detail {
inline std::optional<std::string> previewRoster;
inline std::optional<int> startupFieldScene;
struct RandomRosterChooserContext {int scene;long long boardSession;int round;long long epoch,ticket;};
inline std::optional<RandomRosterChooserContext> startupFieldContext;
// Retained only for validating continuation of the same worker; never a source of next-round field data.
inline std::optional<RandomRosterChooserContext> priorRandomFieldContext;

inline std::optional<int> privateScenarioRound,privateStartupSun;
inline std::optional<int> privateScopedModsIntent;
#ifdef PVZ_NEXT_STRICT_AUTHOR_PERFORMANCE
inline std::optional<bool> authorImprovePerformanceIntent;
#endif
inline bool privateWavelengthEnabled=false;
inline std::vector<std::pair<int,int>> privateWavelengthIntent;
struct PrivateRosterLimit {int wave,type;std::string op;int count;bool operator==(const PrivateRosterLimit&)const=default;};
struct PrivateRosterState {
    std::string allowed;
    std::vector<int> configuredTypes;
    std::vector<PrivateRosterLimit> limits;
    bool rosterDeclared=false,limitsDeclared=false;
};
inline std::optional<PrivateRosterState> privateRosterState;
inline bool exactRosterEnabled=false,exactPreserveFlagBungees=false;
inline std::optional<std::vector<int>> exactBaseIntent;
inline std::map<int,std::vector<int>> exactWaveIntent;
inline bool naturalRosterPortEnabled=false;
inline bool liveExactRosterEnabled=false;
// Raw declarations retain the original ordering, weights and excluded types for host audit.
inline std::optional<std::vector<int>> liveExactBase;
inline std::map<int,std::vector<int>> liveExactWaves;
struct NaturalRosterIntent {std::vector<int> types;int mode;};
inline std::optional<NaturalRosterIntent> naturalRosterIntent;
inline void setPreviewRoster(std::string state){
    if(previewRoster||state.size()!=33||state.find_first_not_of("01?")!=std::string::npos)
        throw std::runtime_error("invalid native preview roster");
    previewRoster=std::move(state);
}
}
// Dedicated private startup declaration. Host must validate an isolated
// native chooser and apply the actual scope before Play, or refuse startup.
// Explicit isolated chooser observation. No fallback to current frame or zero.
inline int PrivateStartupSun(){
    if(!Detail::privateStartupSun||!Detail::privateScenarioRound||Detail::r().started||Detail::hookRegistrationClosed)
        throw std::logic_error("private startup sun requires explicitly authorized native chooser registration");
    return *Detail::privateStartupSun;
}
inline int PrivateStartupRound(){
    if(!Detail::privateScenarioRound||Detail::r().started)throw std::logic_error("private scenario requires native startup chooser round");
    return *Detail::privateScenarioRound;
}
inline void DeclarePrivateScopedMods(int mask){
    if(!Detail::privateScenarioRound||Detail::r().started||Detail::privateScopedModsIntent||mask<0||
#ifdef PVZ_NEXT_STRICT_AUTHOR_PERFORMANCE
       mask>31
#else
       mask>7
#endif
    )
        throw std::logic_error("private scenario scoped modifier declaration refused");
    Detail::privateScopedModsIntent=mask;
}
class PrivateStartupRosterView {
public:
    bool operator[](int type)const{
        if(type<0||type>32||!Detail::privateRosterState||Detail::r().started)
            throw std::logic_error("private native chooser roster requires authorized startup");
        return Detail::privateRosterState->allowed.at(static_cast<std::size_t>(type))=='1';
    }
};
inline PrivateStartupRosterView PrivateStartupZombieTypeList(){
    if(!Detail::privateRosterState)throw std::logic_error("private native chooser roster unavailable");
    return {};
}
inline std::optional<bool> PreviewZombieType(int type){
    if(type<0||type>=33)throw std::out_of_range("preview zombie type");
    if(!Detail::previewRoster)return std::nullopt;
    const char state=(*Detail::previewRoster)[type];
    if(state=='?')return std::nullopt;
    return state=='1';
}
class ZombieTypePreview {
public:
    bool operator[](int type)const{
        auto known=PreviewZombieType(type);
        if(!known.has_value())throw std::runtime_error("zombie preview type unknown: "+std::to_string(type));
        return *known;
    }
};
}
// Source-compatible common indexing, not a mutable native pointer.
// Unknown is never silently converted to false.
inline AvZNext::ZombieTypePreview AGetZombieTypeList(){return {};}
inline AvZNext::ZombieTypePreview AMainObject::ZombieTypeList()const{
    auto& q=AvZNext::Detail::r();q.requireFrame();
    if(this!=&q.current->main)throw std::logic_error("current native main observation required for roster preview");
    return AGetZombieTypeList();
}
// Source-link compatibility for a deliberately prohibited operation: both
// original modes mutate generation inputs. Never silently replace them with
// default spawns or pretend that a read-only preview is an actual spawn list.
enum class ASetZombieMode {AVERAGE,INTERNAL};
namespace AvZNext {
inline void RequirePrivateScenarioRoster(std::vector<int> types,ASetZombieMode mode){
    auto& state=Detail::privateRosterState;
    if(!state||Detail::r().started||state->rosterDeclared||mode!=ASetZombieMode::INTERNAL)
        throw std::logic_error("private native preconfigured roster missing or invalid");
    std::sort(types.begin(),types.end());
    if(types.empty()||types!=state->configuredTypes)throw std::logic_error("private native roster differs from script declaration");
    state->rosterDeclared=true;
}
using PrivateWaveLimit=Detail::PrivateRosterLimit;
inline std::vector<int> ExactRosterTypes(const std::vector<int>& types){
    if(types.empty()||types.size()>50)throw std::invalid_argument("private exact roster type list bounds");
    std::vector<int> result;for(int t:types){
        if(t<0||t>32)throw std::invalid_argument("private exact roster type out of range");
        if(t==1||t==9||t==13||t==19||t==20||t==24)continue; // legacy excluded generation-only types
        result.push_back(t);
    }
    if(result.empty())throw std::invalid_argument("private exact roster no permitted type");
    return result;
}
// Explicit roster-only live registration. No private modifier capability is granted.
inline void RefreshLiveExactPreview(){
    using namespace Detail;
    std::string types(33,'0');
    for(int t:ExactRosterTypes(*liveExactBase))types.at(static_cast<std::size_t>(t))='1';
    for(const auto& [w,raw]:liveExactWaves){
        static_cast<void>(w);
        for(int t:ExactRosterTypes(raw))types.at(static_cast<std::size_t>(t))='1';
    }
    if(exactPreserveFlagBungees||!liveExactWaves.contains(10)||!liveExactWaves.contains(20))types[20]='1';
    previewRoster=std::move(types);
}
inline void DeclareLiveExactBase(const std::vector<int>& types,bool preserveFlagBungees){
    using namespace Detail;
    if(!liveExactRosterEnabled||!previewRoster||r().started||r().runningCallback||liveExactBase)
        throw std::logic_error("legacy exact base requires explicitly authorized startup");
    static_cast<void>(ExactRosterTypes(types));
    liveExactBase=types;exactPreserveFlagBungees=preserveFlagBungees;
    RefreshLiveExactPreview();
}
inline void DeclareLiveExactWave(int wave,const std::vector<int>& types){
    using namespace Detail;
    if(!liveExactRosterEnabled||!liveExactBase||r().started||r().runningCallback||wave<1||wave>20||liveExactWaves.contains(wave))
        throw std::logic_error("legacy exact wave requires declared startup base and unique wave");
    static_cast<void>(ExactRosterTypes(types));
    liveExactWaves.emplace(wave,types);
    RefreshLiveExactPreview();
}
inline void DeclarePrivateExactBase(const std::vector<int>& types,bool preserveFlagBungees=false){
    auto& r=Detail::r();if(!Detail::exactRosterEnabled||!Detail::privateScenarioRound||r.started||Detail::exactBaseIntent)
        throw std::logic_error("legacy exact roster needs explicit local scenario startup");
    Detail::exactBaseIntent=ExactRosterTypes(types);Detail::exactPreserveFlagBungees=preserveFlagBungees;
}
inline void DeclarePrivateExactWave(int wave,const std::vector<int>& types){
    auto& r=Detail::r();if(!Detail::exactRosterEnabled||!Detail::privateScenarioRound||r.started||!Detail::exactBaseIntent||wave<1||wave>20||Detail::exactWaveIntent.contains(wave))
        throw std::logic_error("legacy exact wave override needs explicit startup and unique wave");
    Detail::exactWaveIntent.emplace(wave,ExactRosterTypes(types));
}
inline void RequirePrivateScenarioLimits(std::vector<PrivateWaveLimit> limits){
    auto& state=Detail::privateRosterState;
    if(!state||Detail::r().started||state->limitsDeclared||limits.empty()||limits!=state->limits)
        throw std::logic_error("private native conditional wave limits differ from script declaration");
    state->limitsDeclared=true;
}
}

// Portable startup declarations for AvZ2 (261220); deliberately independent
// from the older AvZ1 fixed-table conventions. No live arbitrary table edits.
#ifdef PVZNEXT_AVZ2_LIVE_EXACT_ROSTER_PORT
#if defined(PVZNEXT_LEGACY_LIVE_EXACT_ROSTER_PORT) || defined(PVZ_NEXT_NATURAL_ROSTER_PORT)
#error "choose one explicitly versioned roster implementation"
#endif
namespace AvZNext {
inline void CheckV2RosterRegistration(const std::vector<int>& ts){
    using namespace Detail;
    if(!liveExactRosterEnabled||!previewRoster||r().started||r().runningCallback)
        throw std::logic_error("AvZ2 exact roster requires approved empty startup chooser");
    if(ts.empty()||ts.size()>50)throw std::invalid_argument("AvZ2 roster list must have 1..50 entries");
    for(int t:ts)if(t<0||t>32||t==1||t==9||t==10||t==13||t==19||t==24||(t>=25&&t<=31))
        throw std::invalid_argument("unsupported AvZ2 exact roster type for ordinary NEXT scenario");
}
}
// Scope: approved native ordinary exact-roster startup, no game mutation by this helper.
namespace AvZNext {
inline Detail::RandomRosterChooserContext GetRandomRosterChooserContext(){
    using namespace Detail;
    if(!liveExactRosterEnabled||!startupFieldContext||!previewRoster||r().started||r().runningCallback)
        throw std::logic_error("random roster context requires approved native chooser v2");
    return *startupFieldContext;
}
}
inline std::vector<int> ACreateRandomTypeList(const std::vector<int>& required={},const std::vector<int>& banned={}){
    using namespace AvZNext::Detail;
    if(!liveExactRosterEnabled||!previewRoster||!startupFieldScene||r().started||r().runningCallback)
        throw std::logic_error("random roster list requires --random-roster-list and ordinary exact startup");
    const int scene=*startupFieldScene;
    if(scene<2||scene>4)throw std::logic_error("random roster list requires current native pool/fog/roof chooser");
    const std::array<int,22> universe{0,2,3,4,5,6,7,8,11,12,14,15,16,17,18,20,21,22,23,32,-1,-2};
    std::set<int> wanted{0},excluded;
    if(scene==4){excluded.insert(11);excluded.insert(14);excluded.insert(8);excluded.insert(17);}
    auto ordinary=[&](int t){return t>=0&&std::find(universe.begin(),universe.end(),t)!=universe.end();};
    for(int t:required){if(!ordinary(t)||excluded.contains(t))throw std::invalid_argument("required zombie type is unavailable");wanted.insert(t);}
    for(int t:banned){if(!ordinary(t)||wanted.contains(t))throw std::invalid_argument("contradictory/unsupported banned zombie");excluded.insert(t);}
    if(!wanted.contains(2)&&!wanted.contains(5)){
        if(excluded.contains(2)&&excluded.contains(5))throw std::invalid_argument("natural roster needs conehead or newspaper");
        wanted.insert(excluded.contains(2)?5:excluded.contains(5)?2:aRandom.Integer(5)?2:5);
    }
    if(wanted.size()>11)throw std::invalid_argument("natural roster permits at most 11 types");
    std::vector<int> candidates,result(wanted.begin(),wanted.end());
    for(int t:universe)if(!wanted.contains(t)&&!excluded.contains(t))candidates.push_back(t);
    auto count=std::min(11-wanted.size(),candidates.size());
    while(count--){auto i=static_cast<std::size_t>(aRandom.Integer(candidates.size()));int t=candidates[i];candidates.erase(candidates.begin()+i);if(t>=0)result.push_back(t);}
    return result;
}
inline void ASetWaveZombies(int wave,const std::vector<int>& types){
    AvZNext::CheckV2RosterRegistration(types);
    if(wave<1||wave>20)throw std::out_of_range("AvZ2 wave outside 1..20");
    AvZNext::Detail::liveExactWaves[wave]=types; // repeated declarations replace the same row
}
#endif
inline void ASetZombies(const std::vector<int>& types,ASetZombieMode mode=ASetZombieMode::AVERAGE){
#if defined(PVZNEXT_AVZ2_LIVE_EXACT_ROSTER_PORT)
    using namespace AvZNext::Detail;
    AvZNext::CheckV2RosterRegistration(types);
    if(mode!=ASetZombieMode::AVERAGE||std::find(types.begin(),types.end(),0)==types.end())
        throw std::invalid_argument("AvZ2 exact base requires AVERAGE and normal zombie");
    liveExactBase=types;liveExactWaves.clear(); // a later base rewrites all earlier rows
    std::string allowed(33,'0');for(int t:types)allowed.at(static_cast<std::size_t>(t))='1';previewRoster=std::move(allowed);
#elif defined(PVZNEXT_LEGACY_LIVE_EXACT_ROSTER_PORT)
#ifndef PVZNEXT_LEGACY_PRESERVE_FLAG_BUNGEES
#error "historical roster variant must be selected explicitly"
#endif
    static_assert(PVZNEXT_LEGACY_PRESERVE_FLAG_BUNGEES==0||PVZNEXT_LEGACY_PRESERVE_FLAG_BUNGEES==1);
    if(mode!=ASetZombieMode::AVERAGE)throw std::invalid_argument("live legacy roster supports AVERAGE only");
    AvZNext::DeclareLiveExactBase(types,PVZNEXT_LEGACY_PRESERVE_FLAG_BUNGEES==1);
#elif defined(PVZ_NEXT_NATURAL_ROSTER_PORT)
    using namespace AvZNext::Detail;
    if(!naturalRosterPortEnabled||!previewRoster||r().started||r().runningCallback||naturalRosterIntent)
        throw std::runtime_error("ASetZombies natural roster port needs explicit startup host approval and native preview");
    if(types.empty()||types.size()>33||std::any_of(types.begin(),types.end(),[](int t){return t<0||t>32;})||
       (mode!=ASetZombieMode::AVERAGE&&mode!=ASetZombieMode::INTERNAL))throw std::invalid_argument("invalid natural roster declaration");
    auto sorted=types;std::sort(sorted.begin(),sorted.end());
    if(std::adjacent_find(sorted.begin(),sorted.end())!=sorted.end())throw std::invalid_argument("duplicate natural roster type");
    naturalRosterIntent=NaturalRosterIntent{std::move(sorted),static_cast<int>(mode)};
#else
    static_cast<void>(types);static_cast<void>(mode);
    throw std::runtime_error("ASetZombies cannot modify the natural NEXT spawn roster; explicitly port to AvZNext::RequireNaturalRoster");
#endif
}
inline void ASetZombies(std::initializer_list<int> types,ASetZombieMode mode=ASetZombieMode::AVERAGE){ASetZombies(std::vector<int>(types),mode);}
namespace AvZNext {
// Explicit porting helper: assert only declared required types are present
// in the native preview. Does not assert eventual counts or distribution.
inline void RequireNaturalRoster(const std::vector<int>& required){
    if(required.empty())throw std::invalid_argument("empty required natural roster");
    std::set<int> seen;
    for(int type:required){
        if(!seen.insert(type).second)throw std::invalid_argument("duplicate required zombie type");
        auto known=PreviewZombieType(type);
        if(!known||!*known)throw std::runtime_error("required native preview type absent or unknown: "+std::to_string(type));
    }
}
}

namespace AvZNext::Detail {
struct DeckIntent {std::vector<int> seeds;int interval;};
inline bool chooserSelectionEnabled=false,deckFillEnabled=false;
inline std::optional<DeckIntent> deckIntent;
inline void selectCards(const std::vector<int>& cards,int interval){
    if(!chooserSelectionEnabled||r().started||r().runningCallback)
        throw std::logic_error("ASelectCards requires opt-in native chooser startup");
    if(deckIntent)throw std::logic_error("only one full deck declaration per AScript");
    if(deckFillEnabled && interval==0)interval=1; // explicit native-paced adaptation, not instant
    if(cards.empty()||cards.size()>10||interval<1||interval>3000)
        throw std::invalid_argument("ASelectCards requires full explicit deck and positive paced interval 1..3000; no random-fill/instant play");
    std::set<int> distinct;int imitators=0;
    std::vector<int> native;native.reserve(cards.size());
    for(int c:cards){
        if(!(c>=0&&c<=47)&&!(c>=49&&c<=88))
            throw std::invalid_argument("ASelectCards invalid seed type or bare imitater");
        if(!distinct.insert(c).second||(c>=49&&++imitators>1))
            throw std::invalid_argument("ASelectCards duplicate seed or multiple imitators");
        native.push_back(c>=49?c-1:c);
    }
    deckIntent=DeckIntent{std::move(native),interval};
}
}
// Exact 241030 public argument shapes; native UI is deliberately paced and
// explicit. Optional partial deterministic fill and paced interval zero
// need the separate explicit deck-fill profile; no random-fill or instant skip.
inline void ASelectCards(const std::vector<int>& cards={},int selectInterval=17){
    AvZNext::Detail::selectCards(cards,selectInterval);
}
inline void ASelectCards(std::initializer_list<int> cards,int selectInterval=17){
    ASelectCards(std::vector<int>(cards),selectInterval);
}

// Explicit host active-script mode starts AScript only inside a native
// bound active frame. In that mode the requested wait is already fulfilled;
// on the default registration path fail visibly instead of pretending.
inline void AWaitForFight(){
    if(!AvZNext::Detail::activeScriptEnabled)
        throw std::runtime_error("AWaitForFight needs --active-script; chooser registration is separate");
    AvZNext::Detail::r().requireFrame();
}
inline APlantArray AMainObject::PlantArray()const{
    auto& r=AvZNext::Detail::r();r.requireFrame();
    if(this!=&r.current->main)throw std::logic_error("plant array must originate from the current frame main object");
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
    throw std::logic_error("original sparse array proof unavailable; cannot present NEXT dense List as original PlantArray");
#else
    if(r.current->originalPlantLookup)return APlantArray(r.current->ScriptPlants(),r.current->epoch,r.current->tick);
    return APlantArray(r.current->plants);
#endif
}
inline AZombieArray AMainObject::ZombieArray()const{
    auto& r=AvZNext::Detail::r();r.requireFrame();
    if(this!=&r.current->main)throw std::logic_error("zombie array must originate from the current observed frame");
    return AZombieArray(r.current->ScriptZombies(),r.current->ScriptZombiesComplete());
}
#ifdef PVZ_NEXT_STRICT_AUTHOR_LEGALITY
inline int AMainObject::Sun()const{
    auto& r=AvZNext::Detail::r();
    if(r.current && &r.current->main==this && r.runningCallback && r.issued){
        r.refreshAuthorLegality();return r.strictObservedSun;
    }
    return sun_; // Initial held frame or an immutable snapshot outside a callback.
}
#endif
#ifdef PVZ_NEXT_STRICT_AUTHOR_FRESH_SEEDCD
inline ASeedArray AMainObject::SeedArray()const{
    auto& rt=AvZNext::Detail::r();rt.requireFrame();
    if(&rt.current->main!=this)throw std::logic_error("stale seed array owner");
    rt.refreshAuthorLegality();
    return ASeedArray(rt.current->seeds,rt.current->epoch,rt.current->tick);
}
#endif
inline int AMainObject::SurvivalRound()const{
    auto& q=AvZNext::Detail::r();q.requireFrame();
    if(this!=&q.current->main||!q.current->survivalRound)
        throw std::logic_error("current visible survival round unavailable; use --survival-round on a native survival fight");
    return *q.current->survivalRound;
}
namespace AvZNext {
inline std::optional<int> ObservedSurvivalRound(){
    auto& q=Detail::r();q.requireFrame();return q.current->survivalRound;
}
}
namespace AvZNext {
class PrivateZombieWavePlan {
    std::vector<std::uint32_t> values_;
public:
    explicit PrivateZombieWavePlan(std::vector<std::uint32_t> values):values_(std::move(values)){}
    std::size_t size()const noexcept{return values_.size();}
    std::uint32_t operator[](std::size_t index)const{return values_.at(index);}
};
}
inline int AMainObject::RefreshCountdown()const{
    const auto& r=AvZNext::Detail::r();
    if(!r.current||&r.current->main!=this||!r.current->privateRefresh)throw std::logic_error("RefreshCountdown requires a separately authorized private AvZ held frame");
    return *r.current->privateRefresh;
}
inline AvZNext::PrivateZombieWavePlan AMainObject::ZombieList()const{
    const auto& r=AvZNext::Detail::r();
    if(!r.current||&r.current->main!=this||!r.current->privateRefresh||r.current->privateWavePlan.empty())throw std::logic_error("ZombieList requires a separately authorized private AvZ held frame");
    return AvZNext::PrivateZombieWavePlan(r.current->privateWavePlan);
}
inline int AMainObject::ZombieTotal()const{
    auto& r=AvZNext::Detail::r();r.requireFrame();
    if(this!=&r.current->main||!r.current->ScriptZombiesComplete())throw std::logic_error("current complete zombie projection unavailable");
    return static_cast<int>(r.current->ScriptZombies().size());
}
// Actual optional script HUD; no native memory, no game-state commands.
enum class APos { RIGHT_TOP, RIGHT_BUTTOM, LEFT_TOP, LEFT_BOTTOM };
constexpr std::uint32_t AArgb(std::uint8_t a,std::uint8_t r,std::uint8_t g,std::uint8_t b){
    return (std::uint32_t(a)<<24)|(std::uint32_t(r)<<16)|(std::uint32_t(g)<<8)|std::uint32_t(b);
}
struct ARect {
    int x=0,y=0,width=0,height=0;
    APos pos=APos::RIGHT_BUTTOM;
    ARect()=default;
    explicit ARect(int a,int b,int w,int h,APos at=APos::RIGHT_BUTTOM):x(a),y(b),width(w),height(h),pos(at){}
};
struct AText {
    std::string text;int x,y;APos pos;bool isHasBkg;
    explicit AText(std::string value,int a,int b,APos at=APos::RIGHT_BUTTOM,bool background=true)
        :text(std::move(value)),x(a),y(b),pos(at),isHasBkg(background){}
};
class APainter {
    std::uint32_t text_=AArgb(255,0,255,255),rect_=AArgb(175,0,0,0);
    static int pos(APos p){int v=static_cast<int>(p);if(v<0||v>3)throw std::invalid_argument("HUD anchor");return v;}
    static void check(int x,int y,int duration){
        if(x<-4096||x>4096||y<-4096||y>4096||duration<1||duration>3000)
            throw std::invalid_argument("HUD coordinate or duration");
    }
    static std::string hex(const std::string& text){
        if(text.empty()||text.size()>80)throw std::invalid_argument("HUD text byte length");
        constexpr char digits[]="0123456789abcdef";std::string out;out.reserve(text.size()*2);
        for(unsigned char b:text){if(b<32||b==127)throw std::invalid_argument("HUD text control character");out+=digits[b>>4];out+=digits[b&15];}
        return out;
    }
public:
    void SetTextColor(std::uint32_t color){text_=color;}
    void SetRectColor(std::uint32_t color){rect_=color;}
    void Draw(const ARect& q,int duration=1)const{
        check(q.x,q.y,duration);
        if(q.width<1||q.width>1024||q.height<1||q.height>1024)throw std::invalid_argument("HUD rectangle size");
        AvZNext::Detail::r().emitHud("rect "+std::to_string(q.x)+" "+std::to_string(q.y)+" "+std::to_string(q.width)+" "+
            std::to_string(q.height)+" "+std::to_string(pos(q.pos))+" "+std::to_string(rect_)+" "+std::to_string(duration));
    }
    void Draw(const AText& q,int duration=1)const{
        check(q.x,q.y,duration);
        AvZNext::Detail::r().emitHud("text "+std::to_string(q.x)+" "+std::to_string(q.y)+" "+std::to_string(pos(q.pos))+" "+
            std::to_string(text_)+" "+std::to_string(rect_)+" "+std::to_string(int(q.isHasBkg))+" "+std::to_string(duration)+" "+hex(q.text));
    }
};
inline APainter aPainter;
inline const AMainObject* AGetMainObject(){auto& r=AvZNext::Detail::r();r.requireFrame();return &r.current->main;}
namespace AvZNext {
inline bool OriginalLawnCoordinatesActive(){auto& r=Detail::r();r.requireFrame();return r.current->originalLawnOffset.has_value();}
inline int OriginalLawnOffset(){auto& r=Detail::r();r.requireFrame();if(!r.current->originalLawnOffset)throw std::logic_error("explicit original lawn coordinate profile unavailable");return *r.current->originalLawnOffset;}
inline OriginalHudMap ObservedOriginalHudMap(){auto& r=Detail::r();r.requireFrame();if(!r.current->originalHudMap)throw std::logic_error("explicit original HUD map profile unavailable");return *r.current->originalHudMap;}
inline std::pair<int,int> OriginalLawnToHud(int x,int y){
    const auto m=ObservedOriginalHudMap();const int offset=OriginalLawnOffset();
    if(x < -4096||x>4096||y < -4096||y>4096)throw std::invalid_argument("original lawn HUD point bounds");
    return {m.boardX+static_cast<int>((x+offset)*m.boardScale),m.boardY+static_cast<int>(y*m.boardScale)};
}
inline ARect OriginalLawnHudRect(int x,int y,int w,int h,APos at=APos::RIGHT_BUTTOM){
    if(w<1||w>1024||h<1||h>1024||x < -4096||x>4096||y < -4096||y>4096)
        throw std::invalid_argument("original lawn HUD rect bounds");
    const auto p=OriginalLawnToHud(x,y);
    const bool left=at==APos::LEFT_TOP||at==APos::LEFT_BOTTOM,top=at==APos::RIGHT_TOP||at==APos::LEFT_TOP;
    const auto q=OriginalLawnToHud(x+(left?-w:w),y+(top?-h:h));
    const int width=std::abs(q.first-p.first),height=std::abs(q.second-p.second);
    if(width<1||width>1024||height<1||height>1024)throw std::invalid_argument("mapped HUD size bounds");
    return ARect(p.first,p.second,width,height,at);
}

}
// Logical NEXT board coordinates from the current native public lattice.
// Fractional columns interpolate horizontal centers, using the nearest
// native column's vertical center (important on the sloped roof).
inline std::pair<int,int> AGridToCoordinate(int row,float col){
    auto& r=AvZNext::Detail::r();r.requireFrame();
    if(row<1||row>r.current->main.Rows()||!std::isfinite(col)||col<1.f||col>9.f)
        throw std::invalid_argument("grid coordinate outside supported board");
    int lo=static_cast<int>(std::floor(col)),hi=static_cast<int>(std::ceil(col));
    int nearest=static_cast<int>(std::lround(col));
    const auto& centers=r.current->originalFullGridAvailable?r.current->originalFullGridCenters:r.current->gridCenters;
    auto at=[&](int c){return centers[static_cast<std::size_t>((row-1)*9+c-1)];};
    auto a=at(lo),b=at(hi),v=at(nearest);
    if(!a||!b||!v)throw std::runtime_error("current public grid coordinate unavailable");
    int x=static_cast<int>(std::lround(a->first+(col-lo)*(b->first-a->first)));
    return {x-r.current->originalLawnOffset.value_or(0),v->second};
}
inline void AGridToCoordinate(int row,float col,int& x,int& y){
    auto value=AGridToCoordinate(row,col);x=value.first;y=value.second;
}
inline int ANowWave(){auto& r=AvZNext::Detail::r();r.requireFrame();return r.current->wave;}
inline int ANowWave(bool allowNegativeTime){
    auto& r=AvZNext::Detail::r();r.requireFrame();
    return r.current->wave+(allowNegativeTime&&r.current->lead>=0?1:0);
}
inline int ANowTime(int wave){return AvZNext::Detail::r().relative(wave);}
inline ATime ANowTime(bool allowNegativeTime){int wave=ANowWave(allowNegativeTime);return {wave,ANowTime(wave)};}
inline ATime ANowTime(){return ANowTime(false);}
inline ATime ANowDelayTime(int delay){
    auto& r=AvZNext::Detail::r();r.requireFrame();
    if(delay<0||delay>30000)throw std::invalid_argument("delay outside supported observed range");
    auto t=ANowTime(true);if(t.time!=INT_MIN&&t.time<=INT_MAX-delay)t.time+=delay;
    t.observedDeadline=static_cast<long long>(r.current->tick)+delay;return t;
}
inline bool ACoroutine::promise_type::Awaiter::await_ready()const{
    auto& r=AvZNext::Detail::r();r.requireFrame();
    if(spec.kind==AvZNext::Detail::Wait::FramePredicate)return spec.predicate();
    const auto status=r.timeStatus(spec.time);
#ifdef PVZ_NEXT_STRICT_AUTHOR_COROUTINE
    // Upstream __AWait::await_ready() returns true on registration at an
    // already passed deadline. No sampled tick is synthesized.
    if(status==AvZNext::Detail::Runtime::Status::Missed){
        std::fputs("NEXT author coroutine: deadline already passed at registration\n",stderr);return true;
    }
#endif
    return status==AvZNext::Detail::Runtime::Status::Due;
}
inline ACoroutine::promise_type::Awaiter ACoroutine::promise_type::await_transform(int delay){return await_transform(ANowDelayTime(delay));}
inline void ABackToMain(bool save=true){
    if(!save)throw std::logic_error("ABackToMain(false) could discard progress; unsupported");
    AvZNext::RequestSafeMenuReturn();
}
// Original 241030 public values. UNAVAILABLE is a NEXT-only sentinel,
// not an original rejection reason and never equal to NIL.
class AAsm {
public:
#ifdef PVZ_NEXT_STRICT_AUTHOR_PERFORMANCE
    // The pinned source requests this before fight start. The host negotiates
    // both actual native optimization intents together before any fight.
    // Non-startup toggles remain outside this compatibility surface.
    static void SetImprovePerformance(bool enabled){
        auto& r=AvZNext::Detail::r();
        if(!AvZNext::Detail::privateScenarioRound||r.started||AvZNext::Detail::privateScopedModsIntent)
            throw std::logic_error("author performance request outside startup scope");
        AvZNext::Detail::authorImprovePerformanceIntent=enabled;
    }
#endif
    enum Mode { ADVENTURE=0,SURVIVAL_NORMAL_STAGE_1=1,SURVIVAL_NORMAL_STAGE_2=2,SURVIVAL_NORMAL_STAGE_3=3,SURVIVAL_NORMAL_STAGE_4=4,SURVIVAL_NORMAL_STAGE_5=5,
      SURVIVAL_HARD_STAGE_1=6,SURVIVAL_HARD_STAGE_2=7,SURVIVAL_HARD_STAGE_3=8,SURVIVAL_HARD_STAGE_4=9,SURVIVAL_HARD_STAGE_5=10,
      SURVIVAL_ENDLESS_STAGE_1=11,SURVIVAL_ENDLESS_STAGE_2=12,SURVIVAL_ENDLESS_STAGE_3=13,SURVIVAL_ENDLESS_STAGE_4=14,SURVIVAL_ENDLESS_STAGE_5=15 };
    enum PlantReject {
        UNAVAILABLE=-1,NIL=0,NOT_HERE=1,ONLY_ON_GRAVES=2,ONLY_IN_POOL=3,
        ONLY_ON_GROUND=4,NEEDS_POT=5,NOT_ON_ART=6,NOT_PASSED_LINE=7,
        NEEDS_UPGRADE=8,NOT_ON_GRAVE=9,NOT_ON_CRATER=10,NOT_ON_WATER=11,
        NEEDS_GROUND=12,NEEDS_SLEEPING=13
    };
    static int GetPlantRejectType(int cardType,int row,int col){
        auto& r=AvZNext::Detail::r();
        if(!r.current)return UNAVAILABLE;
#ifdef PVZ_NEXT_STRICT_AUTHOR_LEGALITY
        r.refreshAuthorLegality();
#endif
        const auto& f=*r.current;
        if(row<0||row>=f.main.Rows()||col<0||col>=9)return NOT_HERE;
        if(cardType<0||cardType>=48)return UNAVAILABLE;
        const auto it=f.plantReject.find(cardType);
        if(it==f.plantReject.end())return UNAVAILABLE;
        std::size_t index=static_cast<std::size_t>(row)*9+col;
        if(index>=it->second.size())return UNAVAILABLE;
        char code=it->second[index];
        if(code>='0'&&code<='9')return code-'0';
        if(code>='A'&&code<='D')return code-'A'+10;
        return UNAVAILABLE;
    }
};
inline int AGetSeedIndex(int type,bool imitator=false){
    auto& r=AvZNext::Detail::r();r.requireFrame();
    if(type<0||type>AM_MELON_PULT)return -1;
    if(type>=AM_PEASHOOTER){type-=AM_PEASHOOTER;imitator=true;}
    if(imitator&&type>=40)return -1;
    for(auto& s:r.current->seeds)
        if(imitator?(s.Type()==AIMITATOR&&s.ImitatorType()==type):s.Type()==type)return s.Index();
    return -1;
}
inline const ASeed* AGetSeedPtr(int type,bool imitator=false){
    auto& r=AvZNext::Detail::r();int index=AGetSeedIndex(type,imitator);
    if(index<0)return nullptr;
    for(auto& s:r.current->seeds)if(s.Index()==index){
#ifdef PVZ_NEXT_STRICT_AUTHOR_FRESH_SEEDCD
        const int card=s.CardType();
        return r.borrowSeed(index,card,r.current->epoch,r.current->tick);
#else
        return &s;
#endif
    }
    return nullptr;
}
// 241030 card-name aliases over current visible seed view; no native pointer.
inline int AGetCardIndex(APlantType type){return type==AIMITATOR?-1:AGetSeedIndex(type);}
inline const ASeed* AGetCardPtr(APlantType type){return type==AIMITATOR?nullptr:AGetSeedPtr(type);}
// Current displayed native price, only for a visible selected packet.
inline int AGetSeedSunVal(int type){
    auto* p=AGetSeedPtr(type);
    auto observed=p?p->ObservedCost():std::nullopt;
    if(!observed)throw std::logic_error("selected native seed price unavailable; request --seed-cost");
    return *observed;
}
// Owned values are revalidated against the current selected fixed slot.
inline int AGetSeedSunVal(const ASeed& seed){
    const auto* now=AGetSeedPtr(seed.CardType());
    if(!now||now->Index()!=seed.Index())throw std::logic_error("seed slot/card no longer visible");
    return AGetSeedSunVal(now->CardType());
}
inline int AGetSeedSunVal(const ASeed* seed){
    if(!seed)throw std::invalid_argument("null seed observation");
    auto& rt=AvZNext::Detail::r();rt.requireFrame();
    // Do not dereference an unrecognized raw address. Runtime-owned
    // fixed-slot borrowed pointers and a current frame's local views are
    // supported. For owned values use the reference overload.
    for(const auto& s:rt.current->seeds)if(&s==seed)return AGetSeedSunVal(s);
    for(const auto& owner:rt.borrowedSeeds)if(owner.get()==seed)return AGetSeedSunVal(*owner);
    throw std::logic_error("unbound seed pointer; use current observed view or owned value reference");
}
inline bool AIsSeedUsable(APlantType type){
    if(type==AIMITATOR)return false;
    auto s=AGetSeedPtr(type);if(!s)return false;
#ifdef PVZ_NEXT_STRICT_AUTHOR_LEGALITY
    auto& r=AvZNext::Detail::r();r.refreshAuthorLegality();
    if(r.issued!=0)return r.strictReady.at(s->Index());
#endif
    return s->CanPickUp();
}
inline bool AIsSeedUsable(const ASeed* seed){return seed&&seed->CanPickUp();}
namespace AvZNext::Detail {
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
#include "held-author-plants.inc"
#endif
inline bool originalPlantSupportLayer(int type){
    return type==APUMPKIN||type==AFLOWER_POT||type==ALILY_PAD||type==ACOFFEE_BEAN;
}
inline void requireOriginalPlantLookupCell(const Frame& f, int row, int col){
    if(row>=1&&row<=6&&col>=1&&col<=9&&f.originalPlantUnavailableCells.contains({row-1,col-1}))
        throw std::logic_error("original plant lookup cell has a native plant absent from this public view");
}
}
namespace AvZNext {
inline bool OriginalPlantLookupActive(){auto& r=Detail::r();r.requireFrame();return r.current->originalPlantLookup;}
inline APlant ResolvePlantHandle(const PlantObservationHandle& h){
    auto& r=Detail::r();r.requireFrame();
    if(!r.current->originalPlantLookup||!Detail::isCurrentObservation(h.Epoch(),h.Tick()))
        throw std::logic_error("stale or unauthorized original plant handle");
    for(const auto& p:r.current->ScriptPlants())if(p.Id()==h.Id())return p;
    throw std::logic_error("observed plant handle identity no longer available");
}
}
namespace AvZNext::Detail {
inline int PublicPlantIndex(int row,int col,int type=-1){
    auto& r=AvZNext::Detail::r();r.requireFrame();const auto& f=*r.current;
    if(!f.originalPlantLookup){
        for(std::size_t i=0;i<f.plants.size();++i){const auto& p=f.plants[i];
            if(p.Row()==row-1&&p.Col()==col-1&&(type==-1||p.Type()==type))return static_cast<int>(i);
        }
        return -1;
    }
    AvZNext::Detail::requireOriginalPlantLookupCell(f,row,col);
    using AvZNext::Detail::originalPlantSupportLayer;
    for(const auto i:f.originalPlantOrder){const auto& p=f.plants.at(i);
        if(p.Row()+1!=row||p.Col()+1!=col)continue;
        const bool support=originalPlantSupportLayer(p.Type());
        if(type==-1){if(!support)return static_cast<int>(i);continue;}
        if(p.Type()==type)return static_cast<int>(i);
        if(!support&&!originalPlantSupportLayer(type))return -2;
    }
    return -1;
}
inline APlant* PublicPlantPtr(int row,int col,int type=-1){
    auto& rt=r();int i=PublicPlantIndex(row,col,type);
    return i<0?nullptr:&rt.current->plants[static_cast<std::size_t>(i)];
}
}
inline int AGetPlantIndex(int row,int col,int type=-1){
    auto& rt=AvZNext::Detail::r();rt.requireFrame();auto& f=*rt.current;
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
    (void)f;const auto answer=AvZNext::Detail::authorFindPlant(row,col,type);
    return answer.sign<0?answer.sign:AvZNext::Detail::requireOriginalArraySlot(answer.id);
#else
    if(!f.originalFullPlantView)return AvZNext::Detail::PublicPlantIndex(row,col,type);
    using AvZNext::Detail::originalPlantSupportLayer;
    for(std::size_t i=0;i<f.originalFullPlants.size();++i){
        const auto& p=f.originalFullPlants[i];
        if(p.Row()+1!=row||p.Col()+1!=col)continue;
        const bool support=originalPlantSupportLayer(p.Type());
        if(type==-1){if(!support)return static_cast<int>(i);continue;}
        if(p.Type()==type)return static_cast<int>(i);
        if(!support&&!originalPlantSupportLayer(type))return -2;
    }
    return -1;
#endif
}
inline APlant* AGetPlantPtr(int row,int col,int type=-1){
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
    const auto v=AvZNext::Detail::authorFindPlant(row,col,type);
    return v.sign<0?nullptr:AvZNext::Detail::authorPlantProxy(v.id);
#else
    auto& r=AvZNext::Detail::r();int i=AGetPlantIndex(row,col,type);
    return i<0?nullptr:&r.current->ScriptPlants()[static_cast<std::size_t>(i)];
#endif
}
inline std::vector<int> AGetPlantIndices(const std::vector<AGrid>& grids,int type){
    if(grids.empty())return {};
    auto& r=AvZNext::Detail::r();r.requireFrame();auto& f=*r.current;
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
    (void)f;std::vector<int> exact;for(const auto& g:grids){auto v=AvZNext::Detail::authorFindPlant(g.row,g.col,type,true);exact.push_back(v.sign<0?v.sign:AvZNext::Detail::requireOriginalArraySlot(v.id));}return exact;
#else
    std::vector<int> indices(grids.size(),-1);
    if(!f.originalPlantLookup){for(std::size_t j=0;j<grids.size();++j)indices[j]=AGetPlantIndex(grids[j].row,grids[j].col,type);return indices;}
    // Batch semantics are distinct: each matching native row overwrites all
    // duplicate requested cells. The original batch type is explicit; -1 is
    // a nonmatching normal type here, not the single-query wildcard.
    using AvZNext::Detail::originalPlantSupportLayer;
    std::vector<std::size_t> fullOrder;
    if(f.originalFullPlantView){for(std::size_t i=0;i<f.originalFullPlants.size();++i)fullOrder.push_back(i);}
    else for(auto g:grids)AvZNext::Detail::requireOriginalPlantLookupCell(f,g.row,g.col);
    for(const auto i:(f.originalFullPlantView?fullOrder:f.originalPlantOrder)){const auto& p=f.ScriptPlants().at(i);
        const int status=p.Type()==type?static_cast<int>(i):
            (!originalPlantSupportLayer(type)&&!originalPlantSupportLayer(p.Type())?-2:-1);
        if(status==-1)continue;
        for(std::size_t j=0;j<grids.size();++j)if(p.Row()+1==grids[j].row&&p.Col()+1==grids[j].col)indices[j]=status;
    }
    return indices;
#endif
}
inline void AGetPlantIndices(const std::vector<AGrid>& grids,int type,std::vector<int>& out){out=AGetPlantIndices(grids,type);}
inline std::vector<APlant*> AGetPlantPtrs(const std::vector<AGrid>& grids,int type){
    if(grids.empty())return {};
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
    std::vector<APlant*> ptrs;for(const auto& g:grids){auto v=AvZNext::Detail::authorFindPlant(g.row,g.col,type,true);ptrs.push_back(v.sign<0?nullptr:AvZNext::Detail::authorPlantProxy(v.id));}return ptrs;
#else
    auto& r=AvZNext::Detail::r();const auto indices=AGetPlantIndices(grids,type);
    std::vector<APlant*> ptrs;ptrs.reserve(indices.size());
    for(int i:indices)ptrs.push_back(i<0?nullptr:&r.current->ScriptPlants().at(static_cast<std::size_t>(i)));
    return ptrs;
#endif
}
inline void AGetPlantPtrs(const std::vector<AGrid>& grids,int type,std::vector<APlant*>& out){out=AGetPlantPtrs(grids,type);}
inline bool AIsZombieExist(int type=-1,int row=-1){
    auto& r=AvZNext::Detail::r();r.requireFrame();
    if(!r.current->ScriptZombiesComplete())throw std::runtime_error("zombie observation unavailable in this scene");
    for(auto& z:r.current->ScriptZombies())if((type<0||z.Type()==type)&&(row<0||z.Row()==row-1))return true;
    return false;
}
template<class T> class AAliveFilter {
    std::function<bool(T*)> predicate;
    // Each filtered range owns its own immutable selection; a default range
    // simply borrows an index into this immutable-by-contract frame. Nested
    // iteration/Size/Empty cannot invalidate either. References remain
    // current-frame borrows, never native pointers.
    struct Selection {
        long long epoch;
        int tick;
        std::vector<T*> values;
    };
    static auto& entities(){
        auto& r=AvZNext::Detail::r();r.requireFrame();
        if constexpr(std::same_as<T,APlant>)return r.current->ScriptPlants();
        else if constexpr(std::same_as<T,AZombie>){
            if(!r.current->ScriptZombiesComplete())throw std::runtime_error("zombie observation unavailable in this scene");
            return r.current->ScriptZombies();
        }else if constexpr(std::same_as<T,ASeed>)return r.current->seeds;
        else if constexpr(std::same_as<T,AItem>){
            if(!r.current->dropsAvailable)throw std::runtime_error("ordinary drop observation unavailable (requires --visible-items)");
            return r.current->items;
        }else if constexpr(std::same_as<T,APlaceItem>){
            if(!r.current->placeItemsAvailable)throw std::runtime_error("place-item observation unavailable in this scene/frame");
            return r.current->placeItems;
        }else static_assert(std::same_as<T,APlant>||std::same_as<T,AZombie>||std::same_as<T,APlaceItem>||std::same_as<T,ASeed>,"observable entity kinds only");
    }
    template<class Visit> void each(Visit&& visit)const{
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
        if constexpr(std::same_as<T,APlant>){for(auto* p:AvZNext::Detail::authorPlantIteration()){if(!predicate||predicate(p))visit(p);}}else
#endif
        for(auto& x:entities()){
            if constexpr(std::same_as<T,ASeed>){if(x.CardType()<0)continue;}
            if(!predicate||predicate(&x))visit(&x);
        }
    }
public:
    class Iterator {
        std::shared_ptr<const Selection> selection;
        std::vector<T>* direct=nullptr;
        long long epoch=0;int tick=0;
        std::size_t index=0;
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
        unsigned long long plantRevision=0;
#endif
        friend class AAliveFilter;
        explicit Iterator(std::shared_ptr<const Selection> value):selection(std::move(value)),epoch(selection->epoch),tick(selection->tick){}
        Iterator(std::vector<T>& value,long long observedEpoch,int observedTick):direct(&value),epoch(observedEpoch),tick(observedTick){skipEmptySeeds();}
        void validate()const{
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
            if constexpr(std::same_as<T,APlant>)if(selection&&plantRevision!=AvZNext::Detail::authorPlantGeneration())throw std::logic_error("plant list changed during iteration; order not comparable");
#endif
            if((selection||direct)&&!AvZNext::Detail::isCurrentObservation(epoch,tick))
                throw std::logic_error("stale alive-filter iteration");
        }
        void skipEmptySeeds(){
            if constexpr(std::same_as<T,ASeed>){
                if(direct)while(index<direct->size()&&(*direct)[index].CardType()<0)++index;
            }
        }
        bool exhausted()const{validate();return selection?index>=selection->values.size():!direct||index>=direct->size();}
    public:
        using iterator_category=std::input_iterator_tag;
        using iterator_concept=std::input_iterator_tag;
        using value_type=T;
        using difference_type=std::ptrdiff_t;
        using pointer=T*;
        using reference=T&;
        Iterator()=default;
        reference operator*()const{if(exhausted())throw std::out_of_range("alive-filter iterator at end");return selection?*selection->values[index]:(*direct)[index];}
        pointer operator->()const{return std::addressof(operator*());}
        Iterator& operator++(){if(exhausted())throw std::out_of_range("alive-filter iterator at end");++index;skipEmptySeeds();return *this;}
        Iterator operator++(int){auto copy=*this;++*this;return copy;}
        friend bool operator==(const Iterator& lhs,const Iterator& rhs){
            const bool a=lhs.exhausted(),b=rhs.exhausted();
            if(a||b)return a&&b;
            return lhs.selection==rhs.selection&&lhs.direct==rhs.direct&&lhs.index==rhs.index;
        }
    };
    AAliveFilter()=default;
    template<class F> requires std::is_invocable_r_v<bool,F,T*>
    explicit AAliveFilter(F&& f):predicate(std::forward<F>(f)){}
    bool Empty()const{return Size()==0;}
    std::size_t Size()const{std::size_t n=0;each([&](T*){++n;});return n;}
    Iterator begin()const{
        auto& liveRuntime=AvZNext::Detail::r();liveRuntime.requireFrame();
        // Unfiltered ranges use an index into the already captured frame;
        // no heap allocation in the engine's frequent default filters.
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
        if constexpr(std::same_as<T,APlant>){
            auto selected=std::make_shared<Selection>(Selection{liveRuntime.current->epoch,liveRuntime.current->tick,{}});
            each([&](T* p){selected->values.push_back(p);});
            Iterator it{std::move(selected)};it.plantRevision=AvZNext::Detail::authorPlantGeneration();return it;
        } else
#endif
        {
        if(!predicate)return Iterator{entities(),liveRuntime.current->epoch,liveRuntime.current->tick};
        auto owned=std::make_shared<Selection>(Selection{liveRuntime.current->epoch,liveRuntime.current->tick,{}});
        each([&](T* p){owned->values.push_back(p);});
        return Iterator{std::move(owned)};
        }
    }
    Iterator end()const{return {};}
};
template<class T> AAliveFilter(std::function<bool(T*)>)->AAliveFilter<T>;
template<class T> AAliveFilter(bool(*)(T*))->AAliveFilter<T>;
inline AAliveFilter<APlant> aAlivePlantFilter;
inline AAliveFilter<AZombie> aAliveZombieFilter;
inline AAliveFilter<AItem> aAliveItemFilter;
inline AAliveFilter<APlaceItem> aAlivePlaceItemFilter;
inline AAliveFilter<ASeed> aAliveSeedFilter;
// Explicit NEXT exact native action scheduling. Only the action is queued;
// arbitrary AConnect callbacks still run at samples and never pretend to
// execute missed game ticks. The native ACK is the authority on outcome.
namespace AvZNext {
inline long long ScheduleCard(const ATime& t,APlantType type,int row,int col){
    if(type<0||type==AIMITATOR||type>AM_MELON_PULT)throw std::invalid_argument("invalid timed seed");
    Detail::r().emitScheduledCard(t,type>=AM_PEASHOOTER?type-1:type,row,col);
    return LastRequestId();
}
}
// ACard returns void here by design. The real AvZ2 returns a newly-created APlant*;
// an asynchronous external controller cannot truthfully produce that pointer.
inline void ACard(APlantType type,int row,float col){
    if(!std::isfinite(col)||std::trunc(col)!=col||col<1||col>9)throw std::invalid_argument("card target must be an integer grid column");
    int n=static_cast<int>(type);if(n==48||n<0||n>88)throw std::invalid_argument("invalid named seed");
#ifdef PVZ_NEXT_STRICT_AUTHOR_LEGALITY
    // Original _CheckCard consults live readiness first; if false it does not click.
    if(!AIsSeedUsable(type)){std::fprintf(stderr,"NEXT original ACard declined: seed %d not usable, no native click\n",n);return;}
#endif
    AvZNext::Detail::r().emit("card",row,static_cast<int>(col),n>=49?n-1:n);
}
inline void ACard(int slot,int row,float col){
    if(slot<1||slot>10||!std::isfinite(col)||std::trunc(col)!=col||col<1||col>9)throw std::invalid_argument("invalid card slot or column");
    AvZNext::Detail::r().emit("card",row,static_cast<int>(col),100+slot);
}
namespace AvZNext {
// Truthful same-held-tick ordinary click success. Snapshot reads still reflect
// the pre-action frame until the next observation; never return a fake APlant*.
inline bool ConfirmedCard(APlantType type,int row,float col){
    if(!std::isfinite(col)||std::trunc(col)!=col||col<1||col>9)
        throw std::invalid_argument("confirmed card requires integral column");
    int n=static_cast<int>(type);
    if(n==48||n<0||n>88)throw std::invalid_argument("invalid named seed");
    return Detail::r().confirmedCard(n>=49?n-1:n,row,static_cast<int>(col));
}
inline bool ConfirmedCard(int slot,int row,float col){
    if(slot<1||slot>10||!std::isfinite(col)||std::trunc(col)!=col||col<1||col>9)
        throw std::invalid_argument("invalid confirmed seed slot or column");
    return Detail::r().confirmedCard(100+slot,row,static_cast<int>(col));
}
// Read-only same-frame public observation; not a native address or a mutable plant.
inline const APlant* ConfirmedPlant(APlantType type,int row,float col){
    int n=static_cast<int>(type);
    if(!std::isfinite(col)||std::trunc(col)!=col||col<1||col>9||n==48||n<0||n>88)
        throw std::invalid_argument("invalid confirmed plant or target");
    const APlant* plant=nullptr;Detail::r().confirmedCard(n>=49?n-1:n,row,static_cast<int>(col),&plant);return plant;
}
inline const APlant* ConfirmedPlant(int slot,int row,float col){
    if(slot<1||slot>10||!std::isfinite(col)||std::trunc(col)!=col||col<1||col>9)
        throw std::invalid_argument("invalid confirmed plant slot or target");
    const APlant* plant=nullptr;Detail::r().confirmedCard(100+slot,row,static_cast<int>(col),&plant);return plant;
}
inline long long RequestObservedCard(APlantType type,int row,float col){
    if(!Detail::r().cardProofEnabled)throw std::logic_error("RequestObservedCard requires --card-proof --exact-sync");
    ACard(type,row,col);return LastRequestId();
}
}
// Original 241030 overload names. Results remain asynchronous receipts;
// returning a native APlant* at dispatch would falsely claim a plant exists.
struct ACardName {APlantType plantType;int row;float col;};
inline void ACard(APlantType type,const std::vector<AGrid>& cells){
    int n=static_cast<int>(type);if(n==48||n<0||n>88)throw std::invalid_argument("invalid named seed");
    AvZNext::Detail::r().emitCardAlternatives(n>=49?n-1:n,cells);
}
inline void ACard(int slot,const std::vector<AGrid>& cells){
    if(slot<1||slot>10)throw std::invalid_argument("invalid card slot");
    AvZNext::Detail::r().emitCardAlternatives(100+slot,cells);
}
inline void ACard(APlantType type,std::initializer_list<AGrid> cells){ACard(type,std::vector<AGrid>(cells));}
inline void ACard(int slot,std::initializer_list<AGrid> cells){ACard(slot,std::vector<AGrid>(cells));}
namespace AvZNext {namespace Detail{
inline std::vector<AGrid> cardGridList(const std::vector<APosition>& positions){
    if(positions.empty()||positions.size()>24)throw std::invalid_argument("invalid card alternative list");
    std::vector<AGrid> cells;
    for(auto p:positions){
        if(!std::isfinite(p.col)||std::trunc(p.col)!=p.col||p.col<1||p.col>9)throw std::invalid_argument("card target must be an integer grid column");
        cells.emplace_back(p.row,static_cast<int>(p.col));
    }
    return cells;
}
}}
inline void ACard(APlantType type,const std::vector<APosition>& positions){ACard(type,AvZNext::Detail::cardGridList(positions));}
inline void ACard(int slot,const std::vector<APosition>& positions){ACard(slot,AvZNext::Detail::cardGridList(positions));}
inline void ACard(const std::vector<ACardName>& cards){
    if(cards.empty()||cards.size()>16)throw std::invalid_argument("invalid card batch length");
    for(auto c:cards)ACard(c.plantType,c.row,c.col);
}
inline void ACard(const std::vector<APlantType>& types,int row,float col){
    if(types.empty()||types.size()>16)throw std::invalid_argument("invalid card batch length");
    for(auto t:types)ACard(t,row,col);
}
inline void ACard(const std::vector<APlantType>& types,const std::vector<AGrid>& cells){
    if(types.empty()||types.size()>16)throw std::invalid_argument("invalid card batch length");
    for(auto t:types)ACard(t,cells);
}
inline void ACard(const std::vector<APlantType>& types,const std::vector<APosition>& cells){ACard(types,AvZNext::Detail::cardGridList(cells));}
inline void ACard(const std::vector<APlantType>& types,std::initializer_list<AGrid> cells){ACard(types,std::vector<AGrid>(cells));}
inline void AShovel(int row,int col){AvZNext::Detail::r().emit("shovel",row,col);}
namespace AvZNext {
// Explicit adaptation of original direct removal to native shovel input.
// Uses current observed layers and unique entity identity. No direct Die(),
// no mutation of hidden targets; terminal native acknowledgement remains authoritative.
inline std::optional<std::pair<int,int>> PriorityShovelTarget(int row,float col,const std::vector<int>& priorities){
    auto& rt=Detail::r();rt.requireFrame();
    if(!std::isfinite(col)||col<.5f||col>=9.5f||row<1||row>rt.current->main.Rows()||priorities.empty())
        throw std::invalid_argument("invalid priority shovel cell");
    int grid=static_cast<int>(col+.5f);
    for(int type:priorities)if(type<-1||type>47)throw std::invalid_argument("invalid priority shovel type");
    for(int type:priorities){
        const APlant* chosen=nullptr;
        for(const auto& p:rt.current->plants){
            if(p.Row()!=row-1||p.Col()!=grid-1||p.Hp()<=0)continue;
            int real=p.Type();
            if(type!=real&&!(type==-1&&real!=APUMPKIN&&real!=AFLOWER_POT&&real!=ALILY_PAD&&real!=ACOFFEE_BEAN))continue;
            if(chosen)throw std::logic_error("ambiguous visible layer for priority shovel");
            chosen=&p;
        }
        if(chosen)return std::make_pair(chosen->Type(),chosen->Id());
    }
    if(rt.current->main.EnemiesHidden())throw std::logic_error("priority shovel cell may be hidden");
    return std::nullopt;
}
inline std::optional<long long> PriorityShovel(int row,float col,const std::vector<int>& priorities={-1,APUMPKIN,AFLOWER_POT,ALILY_PAD,ACOFFEE_BEAN}){
    auto target=PriorityShovelTarget(row,col,priorities);
    if(!target)return std::nullopt;
    return Detail::r().emitPriorityShovel(row,static_cast<int>(col+.5f),target->first,target->second);
}
// Direct removal and player shovel are observably different. These adapters
// preserve the requested priority, not inaccessible native removal rights.
inline std::vector<int> RemovalPriorities(int preferred=-1){
    if(preferred<-1||preferred>47)throw std::invalid_argument("invalid removal preference");
    std::vector<int> out;if(preferred!=-1)out.push_back(preferred);
    for(int t:{-1,static_cast<int>(APUMPKIN),static_cast<int>(AFLOWER_POT),static_cast<int>(ALILY_PAD),static_cast<int>(ACOFFEE_BEAN)})if(t!=preferred||preferred==-1)out.push_back(t);
    return out;
}
struct PriorityRemoval {
    int row;float col;std::vector<int> priorities;
    PriorityRemoval(int r,float c,int preferred=-1):row(r),col(c),priorities(RemovalPriorities(preferred)){}
    PriorityRemoval(int r,float c,const std::vector<int>& p):row(r),col(c),priorities(p){}
};
inline std::vector<std::optional<long long>> PriorityShovelList(const std::vector<PriorityRemoval>& list){
    auto& rt=Detail::r();rt.requireFrame();
    if(list.empty()||list.size()>32)throw std::invalid_argument("priority shovel list length");
    std::vector<std::pair<int,int>> cells;
    for(const auto& p:list){
        if(!std::isfinite(p.col)||p.col<.5f||p.col>=9.5f||p.row<1||p.row>rt.current->main.Rows()||p.priorities.empty()||p.priorities.size()>32)
            throw std::invalid_argument("invalid priority shovel list cell");
        for(int t:p.priorities)if(t<-1||t>47)throw std::invalid_argument("invalid priority shovel list type");
        auto cell=std::make_pair(p.row,static_cast<int>(p.col+.5f));
        if(std::find(cells.begin(),cells.end(),cell)!=cells.end())throw std::invalid_argument("duplicate priority shovel cell needs a later acknowledged frame");
        cells.push_back(cell);
    }
    std::vector<std::optional<std::pair<int,int>>> selected;selected.reserve(list.size());
    int count=0;
    for(const auto& p:list){selected.push_back(PriorityShovelTarget(p.row,p.col,p.priorities));if(selected.back())++count;}
    if(rt.stop||rt.issued>16-count||rt.pending.size()+static_cast<std::size_t>(count)>256||rt.serial>LLONG_MAX-count)
        throw std::runtime_error("priority shovel list exceeds frame operation capacity");
    std::vector<std::optional<long long>> out;out.reserve(list.size());
    for(std::size_t i=0;i<list.size();++i){const auto& p=list[i];const auto& target=selected[i];
        if(target)out.push_back(rt.emitPriorityShovel(p.row,static_cast<int>(p.col+.5f),target->first,target->second));else out.push_back(std::nullopt);
    }
    return out;
}
}
namespace AvZNext {
using HeldRemovalResult=Detail::Runtime::HeldRemovalResult;
inline HeldRemovalResult HeldPriorityShovel(int row,float col,const std::vector<int>& priorities={-1,APUMPKIN,AFLOWER_POT,ALILY_PAD,ACOFFEE_BEAN}){
    if(!std::isfinite(col)||col<.5f||col>=9.5f)throw std::invalid_argument("invalid held removal column");
    return Detail::r().heldRemoval(row,static_cast<int>(col+.5f),priorities);
}
inline std::vector<HeldRemovalResult> HeldPriorityShovelList(const std::vector<PriorityRemoval>& list){
    auto& rt=Detail::r();rt.requireFrame();
    if(list.empty()||list.size()>16||rt.issued>16-static_cast<int>(list.size()))
        throw std::invalid_argument("held removal list capacity");
    std::set<std::pair<int,int>> cells;
    for(const auto& p:list){
        if(!std::isfinite(p.col)||p.col<.5f||p.col>=9.5f||p.row<1||p.row>rt.current->main.Rows()||
           p.priorities.empty()||p.priorities.size()>32||
           std::any_of(p.priorities.begin(),p.priorities.end(),[](int t){return t<-1||t>47;})||
           !cells.emplace(p.row,static_cast<int>(p.col+.5f)).second)
            throw std::invalid_argument("invalid or duplicate held removal list cell");
    }
    std::vector<HeldRemovalResult> out;out.reserve(list.size());
    for(const auto& p:list)out.push_back(HeldPriorityShovel(p.row,p.col,p.priorities));
    return out;
}
}
#if defined(AVZNEXT_MAP_DIRECT_REMOVAL_TO_SHOVEL) && defined(AVZNEXT_MAP_DIRECT_REMOVAL_TO_HELD_SHOVEL)
#error "Choose exactly one explicit original removal migration"
#endif
#if defined(AVZNEXT_MAP_DIRECT_REMOVAL_TO_HELD_SHOVEL)
using ARemovePlantPos=AvZNext::PriorityRemoval;
inline void ARemovePlant(int row,float col,int preferred=-1){(void)AvZNext::HeldPriorityShovel(row,col,AvZNext::RemovalPriorities(preferred));}
inline void ARemovePlant(int row,float col,const std::vector<int>& priorities){(void)AvZNext::HeldPriorityShovel(row,col,priorities);}
inline void ARemovePlant(const std::vector<ARemovePlantPos>& list){(void)AvZNext::HeldPriorityShovelList(list);}
#endif

// An explicit compile-time opt-in is necessary for original direct-removal
// spelling. Ordinary SDK users must not mistake a legal shovel for Die().
#if defined(AVZNEXT_MAP_DIRECT_REMOVAL_TO_SHOVEL)
using ARemovePlantPos=AvZNext::PriorityRemoval;
inline void ARemovePlant(int row,float col,int preferred=-1){(void)AvZNext::PriorityShovel(row,col,AvZNext::RemovalPriorities(preferred));}
inline void ARemovePlant(int row,float col,const std::vector<int>& priorities){(void)AvZNext::PriorityShovel(row,col,priorities);}
inline void ARemovePlant(const std::vector<ARemovePlantPos>& list){(void)AvZNext::PriorityShovelList(list);}
#endif

inline void AShovel(int row,int col,int type){
    if(type==-1){AShovel(row,col);return;}
    if(type<0||type>47)throw std::invalid_argument("unsupported shovel type");
    AvZNext::Detail::r().emit("shovel",row,col,type);
}
inline void AShovel(int row,int col,APlantType type){AShovel(row,col,static_cast<int>(type));}
// Original bool overload is pumpkin-only versus the ordinary center click.
// No reinterpretation as integer plant type, and no private plant removal.
inline void AShovel(int row,int col,bool pumpkin){if(pumpkin)AShovel(row,col,APUMPKIN);else AShovel(row,col);}
inline void AShovel(int row,float col,bool pumpkin){
    if(!std::isfinite(col)||col<1||col>9||std::floor(col)!=col)
        throw std::invalid_argument("shovel requires integer grid column");
    AShovel(row,static_cast<int>(col),pumpkin);
}
inline void AShovel(int row,float col,int type=-1){
    if(!std::isfinite(col)||col<1||col>9||std::floor(col)!=col)
        throw std::invalid_argument("shovel requires integer grid column");
    AShovel(row,static_cast<int>(col),type);
}
struct AShovelPosition{
    int row;float col;int targetType;
    AShovelPosition(int r,float c,int type=-1):row(r),col(c),targetType(type){}
    AShovelPosition(int r,float c,bool pumpkin):AShovelPosition(r,c,pumpkin?static_cast<int>(APUMPKIN):-1){}
    AShovelPosition(int r,float c,APlantType type):AShovelPosition(r,c,static_cast<int>(type)){}
};
inline void AShovel(const std::vector<AShovelPosition>& cells){
    auto& q=AvZNext::Detail::r();q.requireFrame();
    if(cells.empty()||cells.size()>16)throw std::invalid_argument("invalid shovel batch length");
    // Validate the complete requested list before any ordinary input is queued.
    for(const auto& g:cells)
        if(g.row<1||g.row>q.current->main.Rows()||!std::isfinite(g.col)||g.col<1||g.col>9||
           std::floor(g.col)!=g.col||g.targetType<-1||g.targetType>47)
            throw std::invalid_argument("invalid shovel batch grid or plant type");
    if(q.stop||static_cast<std::size_t>(q.issued)+cells.size()>16||q.pending.size()+cells.size()>256||
       q.serial>LLONG_MAX-static_cast<long long>(cells.size()))
        throw std::runtime_error("shovel batch exceeds frame or pending limit");
    for(const auto& g:cells)AShovel(g.row,static_cast<int>(g.col),g.targetType);
}
class AConnectHandle{
protected:
    std::weak_ptr<AvZNext::Detail::Connection> ref;
public:
    AConnectHandle()=default;
    explicit AConnectHandle(const std::shared_ptr<AvZNext::Detail::Connection>& c):ref(c){}
    void Stop(){if(auto c=ref.lock())c->stopped=true;}
    void Pause()noexcept{if(auto c=ref.lock();c&&!c->stopped)c->paused=true;}
    void GoOn()noexcept{
        if(auto c=ref.lock();c&&!c->stopped)c->paused=false;
        else std::fputs("NEXT tick handle: stopped; GoOn rejected\n",stderr);
    }
    bool IsStopped()const noexcept{auto c=ref.lock();return !c||c->stopped;}
    // AvZ 241030 reports stopped handles as paused, not running.
    bool IsPaused()const noexcept{auto c=ref.lock();return !c||c->stopped||c->paused;}
    bool isStopped()const noexcept{return IsStopped();}
    bool isPaused()const noexcept{return IsPaused();}
};
using ATickHandle=AConnectHandle;
// 241030 public collector methods. A single game-owned ordinary collector
// substitutes for private-memory item access. State is requested, not an
// assertion of a physical pickup; use the real host acknowledgement/status.
class AItemCollector{
    static auto& r(){return AvZNext::Detail::r();}
    void change(int state){r().collectorState=state;r().collectorDirty=true;}
public:
    void Start(){change(2);}
    void Stop(){change(0);}
    void Pause(){if(r().collectorState==2)change(1);}
    void GoOn(){if(r().collectorState==1)change(2);}
    bool IsStopped()const noexcept{return r().collectorState==0;}
    bool IsPaused()const noexcept{return r().collectorState!=2;}
    bool isStopped()const noexcept{return IsStopped();}
    bool isPaused()const noexcept{return IsPaused();}
    void SetInterval(int interval){
        if(interval<1||interval>3000)throw std::invalid_argument("collector interval out of bounds");
        r().collectorInterval=interval;r().collectorDirty=true;
    }
    void SetTypeList(const std::vector<int>& types){
        int mask=0;for(int t:types){if((t<1||t>6)&&t!=17&&t!=23)throw std::invalid_argument("only ordinary AvZ drops 1..6,17,23");mask|=1<<(t-1);}
        r().collectorMask=mask;r().collectorDirty=true;
    }
};
inline AItemCollector aItemCollector;

// Original time handle is truthy when a registration was accepted (even
// after that one-shot is consumed); IsStopped remains the NEXT extension
// for live cancellation/status, not a proof that a callback has executed.
class ATimeConnectHandle : public AConnectHandle {
    bool registered=false;
public:
    ATimeConnectHandle()=default;
    explicit ATimeConnectHandle(const std::shared_ptr<AvZNext::Detail::Connection>& c):AConnectHandle(c),registered(bool(c)){}
    operator bool()const noexcept{return registered;}
};
using ACoroutineOp=std::function<ACoroutine()>;
class ACoFunctor{
    std::shared_ptr<ACoroutineOp> op;
public:
    template<class F> requires std::is_invocable_r_v<ACoroutine,F>
    explicit ACoFunctor(F&& f):op(std::make_shared<ACoroutineOp>(std::forward<F>(f))){}
    void operator()()const{
        if(op){auto keep=op;AvZNext::Detail::r().launch([keep]{return (*keep)();});}
    }
};
template<class F> requires std::is_invocable_r_v<ACoroutine,F>
inline void ACoLaunch(F&& f){AvZNext::Detail::r().launch(std::forward<F>(f));}
namespace AvZNext::Detail {
template<class F> std::function<void()> wrap(F&& op){
    using Fn=std::decay_t<F>;
    auto owner=std::make_shared<Fn>(std::forward<F>(op));
    if constexpr(std::same_as<std::invoke_result_t<Fn&>,ACoroutine>){
        // The lambda object remains leased by the coroutine task until destruction.
        return [owner]{r().launch([owner](){return (*owner)();});};
    }else{
        static_assert(std::same_as<std::invoke_result_t<Fn&>,void>,"callback must return void or ACoroutine");
        return [owner]{(*owner)();};
    }
}
}
// Owning battle runner: stops on destruction, unlike a copied AConnectHandle.
// Coroutine operations launch once per fresh observed battle frame, as in
// the original API, subject to NEXT's bounded scheduler. Running tasks survive
// Pause, but Stop/destruction cancel their future work (safe external lease).
class ATickRunnerWithNoStart : public ATickHandle {
public:
    enum RunMode{ONLY_FIGHT=0,GLOBAL=1,AFTER_INJECT=2,__COUNT=3};
    ATickRunnerWithNoStart()=default;
    ATickRunnerWithNoStart(const ATickRunnerWithNoStart&)=delete;
    ATickRunnerWithNoStart& operator=(const ATickRunnerWithNoStart&)=delete;
    ATickRunnerWithNoStart(ATickRunnerWithNoStart&&)=delete;
    ATickRunnerWithNoStart& operator=(ATickRunnerWithNoStart&&)=delete;
    ~ATickRunnerWithNoStart(){Stop();}

    template<class F> requires std::is_invocable_v<F> &&
        (std::same_as<std::invoke_result_t<F>,void>||std::same_as<std::invoke_result_t<F>,ACoroutine>)
    explicit ATickRunnerWithNoStart(F&& op,int runMode=ONLY_FIGHT,int priority=0){
        _Start(std::forward<F>(op),runMode,priority);
    }
protected:
    template<class F> requires std::is_invocable_v<F> &&
        (std::same_as<std::invoke_result_t<F>,void>||std::same_as<std::invoke_result_t<F>,ACoroutine>)
    void _Start(F&& op,int runMode,int priority=0){
        if(runMode!=ONLY_FIGHT||priority<-20||priority>20)
            throw std::invalid_argument("only ONLY_FIGHT observed callbacks and priority [-20,20]");
        auto c=std::make_shared<AvZNext::Detail::Connection>();
        c->priority=priority;c->predicate=[] {return true;};
        if constexpr(std::same_as<std::invoke_result_t<F>,ACoroutine>){
            using Fn=std::decay_t<F>;
            auto own=std::make_shared<Fn>(std::forward<F>(op));
            std::weak_ptr<AvZNext::Detail::Connection> weak=c;
            c->invoke=[own,weak]{
                if(auto scope=weak.lock();scope&&!scope->stopped)
                    AvZNext::Detail::r().launch([own]{return (*own)();},scope);
            };
        }else c->invoke=AvZNext::Detail::wrap(std::forward<F>(op));
        AvZNext::Detail::r().registerConnection(c);
        ref=c;
    }
};
class ATickRunner : public ATickRunnerWithNoStart {
public:
    ATickRunner()=default;
    template<class F> requires std::is_invocable_v<F> &&
        (std::same_as<std::invoke_result_t<F>,void>||std::same_as<std::invoke_result_t<F>,ACoroutine>)
    explicit ATickRunner(F&& op,int runMode=ONLY_FIGHT,int priority=0){
        _Start(std::forward<F>(op),runMode,priority);
    }
    template<class F> requires std::is_invocable_v<F> &&
        (std::same_as<std::invoke_result_t<F>,void>||std::same_as<std::invoke_result_t<F>,ACoroutine>)
    void Start(F&& op,int runMode=ONLY_FIGHT,int priority=0){
        if(!IsStopped()){
            // Original Start does not replace an active/paused operation.
            std::fputs("NEXT ATickRunner: Start rejected; operation already registered\n",stderr);
            return;
        }
        _Start(std::forward<F>(op),runMode,priority);
    }
};
template<class F> requires (std::is_invocable_v<F> &&
        (std::same_as<std::invoke_result_t<F>,void>||std::same_as<std::invoke_result_t<F>,ACoroutine>||
         std::is_invocable_r_v<bool,F>))
inline ATimeConnectHandle AConnect(const ATime& t,F&& op){
    if(!t.observedDeadline&&(t.wave<1||t.wave>999||t.time<-1800||t.time>30000))throw std::invalid_argument("unsupported time registration");
    auto c=std::make_shared<AvZNext::Detail::Connection>();c->time=t;
    if constexpr(std::is_invocable_r_v<bool,F>){
        // 241030's timed bool session starts an ONLY_FIGHT runner when the
        // time connection fires, runs while the callback returns true, and
        // stops on false. Its scheduling handle does not own the later runner.
        using Fn=std::decay_t<F>;
        auto owner=std::make_shared<Fn>(std::forward<F>(op));
        c->invoke=[owner]{
            auto session=std::make_shared<AvZNext::Detail::Connection>();
            session->predicate=[] {return true;};
            std::weak_ptr<AvZNext::Detail::Connection> weak=session;
            session->invoke=[owner,weak]{
                if(!(*owner)())if(auto live=weak.lock())live->stopped=true;
            };
            AvZNext::Detail::r().registerConnection(std::move(session));
        };
    }else c->invoke=AvZNext::Detail::wrap(std::forward<F>(op));
    AvZNext::Detail::r().registerConnection(c);return ATimeConnectHandle(c);
}
template<class P,class F> requires (std::is_invocable_r_v<bool,P> && std::is_invocable_v<F>)
inline AConnectHandle AConnect(P&& predicate,F&& op,int runMode=ATickRunner::ONLY_FIGHT,int priority=0){
    if(runMode!=ATickRunner::ONLY_FIGHT||priority<-20||priority>20)
        throw std::invalid_argument("only ONLY_FIGHT observed callbacks and priority [-20,20]");
    auto c=std::make_shared<AvZNext::Detail::Connection>();c->predicate=std::forward<P>(predicate);c->priority=priority;c->invoke=AvZNext::Detail::wrap(std::forward<F>(op));
    AvZNext::Detail::r().registerConnection(c);return AConnectHandle(c);
}

namespace AvZNext {
inline void DeclarePrivateWavelength(const std::vector<ATime>& times){
    auto& rt=Detail::r();
    if(!Detail::privateWavelengthEnabled||!Detail::privateScenarioRound||rt.started||times.empty()||times.size()+Detail::privateWavelengthIntent.size()>20)
        throw std::logic_error("ASetWavelength requires a separately authorized private native timing profile at startup");
    auto prospective=Detail::privateWavelengthIntent;
    for(const auto& t:times){
        bool flag=t.wave%10==9;
        if(t.observedDeadline||t.wave<1||t.wave>=100||t.time<(flag?1346:601)||t.time>(flag?5245:3100)||
           std::any_of(prospective.begin(),prospective.end(),[&](const auto& x){return x.first==t.wave;}))
            throw std::invalid_argument("private wavelength bounds or duplicate wave");
        prospective.emplace_back(t.wave,t.time);
    }
    Detail::privateWavelengthIntent=std::move(prospective);
    for(const auto& t:times)AConnect(ATime(t.wave,1),[wave=t.wave,length=t.time]{
        auto& r=Detail::r();r.requireFrame();
        if(!r.out||r.current->wave!=wave||r.current->anchor!=r.current->tick-1)throw std::logic_error("private wavelength must execute at native wave anchor +1");
        *r.out<<"WAVELENGTH "<<wave<<' '<<length<<'\n'<<std::flush;
        std::string response,tag,extra;int tick,w,l,cd;
        if(!std::getline(std::cin,response)||response.size()>120)throw std::runtime_error("missing native wavelength acknowledgement");
        std::istringstream in(response);in.imbue(std::locale::classic());
        if(!(in>>tag>>tick>>w>>l>>cd)||in>>extra||tag!="WAVELENGTH_RESULT"||tick!=r.current->tick||w!=wave||l!=length||
            cd!=length-(wave%10==9?745:0)-1)throw std::runtime_error("native private wavelength acknowledgement mismatch");
    });
}
}
inline void ASetWavelength(const std::vector<ATime>& times){AvZNext::DeclarePrivateWavelength(times);}
inline void ASetWavelength(int wave,int wavelength){AvZNext::DeclarePrivateWavelength({ATime(wave,wavelength)});}
// Original-name source adapter. Changes real dancer behavior only in a
// separately authorized private local debug host; never ordinary gameplay.
class AMaidCheats {
    inline static int requested_=0;
    inline static bool startupRegistered_=false;
    static void apply(int mode){
        auto& rt=AvZNext::Detail::r();rt.requireFrame();
        if(!rt.runningCallback||!rt.out)throw std::logic_error("private maid requires a held native callback");
        *rt.out<<"MAID "<<mode<<'\n'<<std::flush;
        std::string text,tag,extra;int tick,confirmed;
        if(!std::getline(std::cin,text)||text.size()>64)throw std::runtime_error("missing private maid response");
        std::istringstream in(text);
        if(!(in>>tag>>tick>>confirmed)||in>>extra||tag!="MAID_RESULT"||tick!=rt.current->tick||confirmed!=mode)
            throw std::runtime_error("invalid native private maid response");
    }
    static void set(int mode){
        const char* scope=std::getenv("PVZ_AVZ2_PRIVATE_MAID");
        if(!scope||std::string_view(scope)!="1")throw std::logic_error("AMaidCheats requires explicit dedicated private maid host");
        auto& rt=AvZNext::Detail::r();requested_=mode;
        if(rt.runningCallback){apply(mode);return;}
        if(rt.finishedFight&&mode==0)return; // native automatically clears on departure
        if(rt.started)throw std::logic_error("private maid request outside active fight");
        if(!startupRegistered_){
            startupRegistered_=true;
            AConnect([done=false]()mutable{if(done)return false;done=true;return true;},[]{apply(requested_);},ATickRunner::ONLY_FIGHT,-20);
        }
    }
public:
    static void CallPartner(){set(1);}
    static void Dancing(){set(2);}
    static void Move(){set(3);}
    static void Stop(){set(0);}
};
namespace AvZNext {
inline const Detail::Frame& PrivateEntityFrame(){
    auto& rt=Detail::r();rt.requireFrame();
    if(!rt.current->privateEntitiesAvailable)throw std::logic_error("private entity profile required");
    return *rt.current;
}
inline std::vector<PrivateZombieObservation> PrivateCurrentZombieArray(){return PrivateEntityFrame().privateZombies;}
inline std::vector<PrivateZombieObservation> PrivateZombiesFromWave(int fromWave){
    if(fromWave<0)throw std::invalid_argument("invalid native zombie origin wave");
    auto result=PrivateCurrentZombieArray();std::erase_if(result,[=](const auto& z){return z.AtWave()!=fromWave;});return result;
}
inline std::vector<PrivateZombieObservation> PrivateNewWaveZombies(){
    const auto& frame=PrivateEntityFrame();
    if(frame.wave<1||frame.anchor!=frame.tick)throw std::logic_error("new zombie cohort requires actual native wave anchor");
    return PrivateZombiesFromWave(frame.wave-1);
}
inline int PrivateRecentlyEaten(const APlant& p){
    const auto& frame=PrivateEntityFrame();
    for(const auto& v:frame.privatePlants)if(v.id==p.Id()&&v.type==p.Type()&&v.row==p.Row()&&v.col==p.Col()&&v.hp==p.Hp())return v.recentlyEaten;
    throw std::logic_error("private plant observation no longer current");
}
inline int PrivateZombieBodyMax(const AZombie& z){
    const auto& frame=PrivateEntityFrame();
    for(const auto& v:frame.privateZombies)if(v.id==z.Id()&&v.type==z.Type()&&v.row==z.Row()&&v.hp==z.Hp()&&v.NativeBoardAbscissa()==z.NativeBoardAbscissa())return v.maxHp;
    throw std::logic_error("private zombie observation no longer current");
}
inline std::vector<float> EstimatePrivateGroundMotion(int id,int horizon){
    const auto& frame=PrivateEntityFrame();auto& rt=Detail::r();
    if(!rt.out||horizon<1||horizon>820||id<0)throw std::invalid_argument("private ground motion request");
    *rt.out<<"MOTION "<<id<<' '<<horizon<<'\n'<<std::flush;
    std::string line,tag,extra;int tick,identity,count;
    if(!std::getline(std::cin,line)||line.size()>120)throw std::runtime_error("missing private motion response");
    std::istringstream header(line);header.imbue(std::locale::classic());
    if(!(header>>tag>>tick>>identity>>count)||header>>extra||tag!="MOTION_RESULT"||tick!=frame.tick||identity!=id||(count!=0&&count!=horizon+1))
        throw std::runtime_error("invalid private motion response");
    if(!count)throw std::domain_error("motion estimate unsupported by current native state");
    std::vector<float> result;result.reserve(static_cast<std::size_t>(count));
    for(int k=0;k<count;k++){
        if(!std::getline(std::cin,line)||line.size()>120)throw std::runtime_error("truncated private motion response");
        std::istringstream in(line);in.imbue(std::locale::classic());float x;
        if(!(in>>tag>>x)||in>>extra||tag!="MX"||!std::isfinite(x))throw std::runtime_error("invalid motion record");
        result.push_back(x-frame.originalLawnOffset.value_or(0));
    }
    return result;
}
// Actual private native checkpoint recorder with optional independently
// authorized history viewer. Intentionally not original AReplay memory rollback:
// it never restores historical state into the active gameplay process.
class PrivateHistoryRecorder {
    struct State {bool active=false,configured=false,playing=false,paused=false;int max=2000,interval=10,first=-1;long long start=0,end=0,playIndex=-1;};
    std::shared_ptr<State> state_=std::make_shared<State>();
    AConnectHandle runner_;
    static bool request(State& state,const std::string& op,const std::string& args=""){
        auto& rt=Detail::r();rt.requireFrame();
        if(!rt.out||!rt.current||!rt.runningCallback)throw std::logic_error("private history requires held callback");
        *rt.out<<"HISTORY "<<op<<args<<'\n'<<std::flush;
        std::string text,tag,ack,extra;int tick,ok;long long start,end;
        if(!std::getline(std::cin,text)||text.size()>128)throw std::runtime_error("missing private native history response");
        std::istringstream reply(text);
        if(!(reply>>tag>>ack>>tick>>ok>>start>>end)||reply>>extra||tag!="HIST_RESULT"||ack!=op||
           tick!=rt.current->tick||(ok!=1&&!(ok==0&&(op=="show"||op=="play"||op=="step")))||start<0||end<start||end>INT_MAX||
           end-start>state.max)throw std::runtime_error("invalid private native history acknowledgement");
        if(op=="capture"&&end!=state.end+1)throw std::runtime_error("native history failed to advance index");
        state.start=start;state.end=end;return ok==1;
    }
public:
    PrivateHistoryRecorder()=default;
    PrivateHistoryRecorder(const PrivateHistoryRecorder&)=delete;
    PrivateHistoryRecorder& operator=(const PrivateHistoryRecorder&)=delete;
    void SetMaxSaveCnt(long long count){
        if(state_->active||state_->configured||count<1||count>2000)throw std::invalid_argument("private history count bounds or already recording");
        state_->max=static_cast<int>(count);
    }
    void StartRecord(int interval=10,long long startIdx=0){
        const char* scope=std::getenv("PVZ_AVZ2_PRIVATE_HISTORY");
        if(scope==nullptr||std::string_view(scope)!="1")throw std::logic_error("private native history recorder requires separately authorized local host");
        if(state_->active||state_->configured||interval<1||interval>10000||startIdx<0||startIdx>=INT_MAX)throw std::invalid_argument("private history interval/index/state");
        auto state=state_;state->active=true;state->interval=interval;state->start=state->end=startIdx;
        runner_=AConnect([state]{return state->active;},[state]{
            int tick=AGetMainObject()->GameClock();
            if(!state->configured){
                request(*state,"start"," "+std::to_string(state->interval)+" "+std::to_string(state->max)+" "+std::to_string(state->start));
                state->configured=true;state->first=tick;
            }
            if((tick-state->first)%state->interval==0)request(*state,"capture"," "+std::to_string(state->end));
        },ATickRunner::ONLY_FIGHT,-20);
    }
    void Stop(){
        if(!state_->active)return;
        if(state_->configured&&Detail::r().runningCallback)request(*state_,"stop");
        state_->active=false;runner_.Stop();
    }
    // Explicit historical viewer adaptation. These synchronous independent
    // renders leave the actual live board unchanged, not original memory rollback.
    bool ShowOneTick(long long index){return request(*state_,"show"," "+std::to_string(index));}
    bool StartPlayback(long long index){bool ok=request(*state_,"play"," "+std::to_string(index));if(ok){state_->playing=true;state_->paused=false;state_->playIndex=index;}return ok;}
    bool PlayNext(){bool ok=request(*state_,"step");if(ok)++state_->playIndex;return ok;}
    void PausePlayback(){request(*state_,"pauseplay");state_->paused=true;}
    void ResumePlayback(){request(*state_,"resumeplay");state_->paused=false;}
    void StopPlayback(){request(*state_,"stopplay");state_->playing=false;state_->paused=false;state_->playIndex=-1;}
    bool IsPlaying()const noexcept{return state_->playing;}
    bool IsPlaybackPaused()const noexcept{return state_->paused;}
    long long GetPlayIdx()const noexcept{return state_->playIndex;}
    bool IsRecording()const noexcept{return state_->active;}
    long long GetStartIdx()const noexcept{return state_->start;}
    long long GetEndIdx()const noexcept{return state_->end;}
    long long GetRecordIdx()const noexcept{return state_->end;}
};
}
// Only explicit startup subscriptions scoped to the native fighting board.
template<class F> requires std::is_invocable_v<F>
inline AConnectHandle AConnect(char key,F&& op){
    auto& rt=AvZNext::Detail::r();
    if(!rt.boardKeysEnabled||rt.started||rt.runningCallback)
        throw std::logic_error("key AConnect requires startup --board-keys --exact-sync");
    int code=static_cast<unsigned char>(key);if(code>='a'&&code<='z')code-=32;
    if(!((code>='A'&&code<='Z')||(code>='0'&&code<='9')))throw std::invalid_argument("only game-focused A-Z and 0-9 action keys");
    if(rt.heldBoardKeys.contains(code))throw std::logic_error("cannot mix typed held and ordinary edges for one key");
    rt.subscribedBoardKeys.insert(code);
    return AConnect([code]{const auto& keyRuntime=AvZNext::Detail::r();
        return keyRuntime.current&&keyRuntime.current->boardKeysAvailable&&keyRuntime.current->boardKeys.contains(code);
    },[code,fn=AvZNext::Detail::wrap(std::forward<F>(op))]()mutable{
        auto& keyRuntime=AvZNext::Detail::r();
        struct KeyScope{int& slot;int saved;~KeyScope(){slot=saved;}} scope{keyRuntime.activeMouseKey,keyRuntime.activeMouseKey};
        keyRuntime.activeMouseKey=code;fn();
    });
}
// AvZ 241030 AKey uses an unsigned virtual-key code, not a text character.
using AKey=std::uint32_t;
// Narrow portable source bridge: only startup board-focus A-Z/0-9 key edges.
// No global/menu keyboard listener, private memory or native key injection.
// The original GLOBAL/priority overload has no equivalent here.
template<class K,class F> requires std::same_as<std::remove_cvref_t<K>,AKey> && std::is_invocable_v<F>
inline AConnectHandle AConnect(K&& key,F&& op){
    // Validate before narrowing; e.g. 0x14b must not accidentally bind 'K'.
    // Lowercase virtual-key values are not the A-Z virtual-key codes.
    if(!((key>='A'&&key<='Z')||(key>='0'&&key<='9')))
        throw std::invalid_argument("AKey only supports startup game-focused A-Z and 0-9 virtual-key codes");
    auto& rt=AvZNext::Detail::r();
    if(!rt.boardKeysEnabled||rt.started||rt.runningCallback)
        throw std::logic_error("AKey AConnect requires startup --board-keys --exact-sync");
    if(rt.subscribedBoardKeys.contains(static_cast<int>(key)))
        throw std::logic_error("AKey duplicate startup binding; explicit unique keys required");
    auto handle=AConnect(static_cast<char>(key),std::forward<F>(op));
    if(rt.keyPressEnabled)rt.heldBoardKeys.insert(static_cast<int>(key));
    return handle;
}
inline std::pair<int,int> AObservedMouseCell(){
    auto& rt=AvZNext::Detail::r();rt.requireFrame();
    if(!rt.boardMouseEnabled||!rt.current->boardMouseAvailable||rt.activeMouseKey<0)throw std::logic_error("mouse position requires explicit board-key mouse event callback");
    auto it=rt.current->boardMouse.find(rt.activeMouseKey);
    if(it==rt.current->boardMouse.end()||it->second.first<0)throw std::domain_error("no observed in-lawn mouse at key edge");
    return it->second;
}
inline void ASetReloadCancelKey(char key='C'){
    auto& rt=AvZNext::Detail::r();
    int code=static_cast<unsigned char>(key);if(code>='a'&&code<='z')code-=32;
    if(!AvZNext::Detail::reloadMetadataEnabled||AvZNext::Detail::reloadIntent==AReloadMode::NONE||
       !rt.boardKeysEnabled||rt.started||rt.runningCallback||rt.reloadCancelKey>=0||
       rt.reloadCancelExpected!=code||!((code>='A'&&code<='Z')||(code>='0'&&code<='9')))
        throw std::logic_error("reload cancellation requires authorized startup close key and non-NONE reload mode");
    if(rt.heldBoardKeys.contains(code))throw std::logic_error("reload key cannot be a typed held key");
    rt.reloadCancelKey=code;rt.subscribedBoardKeys.insert(code);
}
inline int AMouseRow(){return AObservedMouseCell().first;}
inline float AMouseCol(){return AObservedMouseCell().second/100.0f;}

namespace AvZNext::Detail {
inline void verifyObservedWaveLength(int wave,int expected){
    const auto& anchors=r().anchors;
    auto a=anchors.find(wave),b=anchors.find(wave+1);
    if(a==anchors.end()||b==anchors.end())throw std::runtime_error("native wave anchors unavailable");
    const int actual=b->second-a->second;
    std::fprintf(stderr,"NEXT native wave verification wave %d expected %d actual %d\n",wave,expected,actual);
    if(actual!=expected)throw std::runtime_error("native waveform differs; no assumed or forced wavelength");
}
}
// Explicit observation-only migration of the original promise. This never
// adds assumed future anchors or permits an otherwise unknown timed action.
inline void AAssumeWavelength(const std::vector<ATime>& values){
#ifndef PVZ_NEXT_VERIFY_DSL_TRIG
    (void)values;
    throw std::logic_error("AAssumeWavelength requires explicit PVZ_NEXT_VERIFY_DSL_TRIG; only observed verification is supported");
#else
    auto& rt=AvZNext::Detail::r();
    if(values.empty()||values.size()>256)throw std::invalid_argument("invalid wave verification list");
    std::set<int> seen;
    std::vector<std::pair<int,int>> future;
    for(auto t:values){
        if(t.observedDeadline||t.wave<1||t.wave>=999||t.time<1||t.time>30000||!seen.insert(t.wave).second)
            throw std::invalid_argument("invalid or duplicate wave verification");
        if(rt.anchors.contains(t.wave)&&rt.anchors.contains(t.wave+1))
            AvZNext::Detail::verifyObservedWaveLength(t.wave,t.time);
        else{
            if(rt.runningCallback&&rt.current->wave>=t.wave+1)throw std::logic_error("missed waveform observation");
            future.emplace_back(t.wave,t.time);
        }
    }
    std::erase_if(rt.connections,[](const auto& c){return c->stopped;});
    if(rt.connections.size()+future.size()>256)throw std::length_error("wave verification connection limit");
    std::vector<ATimeConnectHandle> handles;
    try{for(auto [wave,len]:future)handles.push_back(AConnect(ATime(wave+1,0),[=]{AvZNext::Detail::verifyObservedWaveLength(wave,len);}));}
    catch(...){for(auto& h:handles)h.Stop();throw;}
#endif
}
inline void AAssumeWavelength(int wave,int length){AAssumeWavelength({ATime(wave,length)});}
// Explicit host pacing ceiling over the existing one-native-tick lease.
// The native game clock, frame counter, RNG, update and physics are not changed.

// Explicit effect verification migration: never change an activation timer.
// Requires an actual ordinary ash card/coffee intent in the current frame.
#ifdef PVZ_NEXT_STRICT_AUTHOR_ASH
namespace AvZNext { inline void StrictAuthorObservedAshTime(APlantType,int); }
#endif
inline void ASetPlantActiveTime(APlantType type,int delay){
#ifdef PVZ_NEXT_STRICT_AUTHOR_ASH
    // Strict port is compile-time opt-in. Native pre-existing consent/scope checks
    // still apply, and no game-memory layout or external process writes are used.
    if(type==AICE_SHROOM||type==ADOOM_SHROOM){AvZNext::StrictAuthorObservedAshTime(type,delay);return;}
#endif
    auto& r=AvZNext::Detail::r();r.requireFrame();
    if(!r.plantEffectsEnabled)throw std::logic_error("ASetPlantActiveTime requires --plant-effects --exact-sync; forced native timing unsupported");
    if(!r.ashType(type)||delay<1||delay>1000||r.current->tick>INT_MAX-delay-2)
        throw std::invalid_argument("unsupported effect type or verification interval");
    const auto match=std::count_if(r.effectIntents.begin(),r.effectIntents.end(),[&](const auto& i){return i.type==type;});
    if(match!=1)throw std::logic_error("effect verification requires one unambiguous same-frame ordinary ash intent");
    auto it=std::find_if(r.effectIntents.begin(),r.effectIntents.end(),[&](const auto& i){return i.type==type;});
    const auto intent=*it;
    if(!r.effectVerifications.insert(intent.request).second)throw std::logic_error("duplicate effect verification");
    const int target=intent.tick+delay;
    try{
        AConnect(ANowDelayTime(1),[intent,target,identity=intent.identity]() mutable -> bool {
            auto& rt=AvZNext::Detail::r();
            const int now=rt.current->tick;
#ifdef PVZ_NEXT_EFFECT_EXACT_ONLY
            constexpr int tolerance=0;
#else
            constexpr int tolerance=2;
#endif
            auto checkAck=[&](long long id){
                if(!id)return true;
                const auto* a=AvZNext::Ack(id);
                if(!a){if(now>intent.tick+2)throw std::runtime_error("actual ash action acknowledgment missing");return false;}
                if(a->result!="planted")throw std::runtime_error("ordinary ash action was rejected: "+a->result);
                return true;
            };
            if(!checkAck(intent.request)||!checkAck(intent.plantRequest))return true;
            if(identity<0){
                for(const auto& p:rt.current->plants)if(p.Row()==intent.row-1&&p.Col()==intent.col-1&&p.Type()==intent.type){identity=p.Id();break;}
                if(identity<0){if(now>intent.tick+2)throw std::runtime_error("planted ash identity not observed");return true;}
            }
            for(const auto& e:rt.current->plantEffects){
                if(e.identity!=identity||e.type!=intent.type||e.row!=intent.row||e.col!=intent.col)continue;
                const int delta=e.tick-target;
                std::fprintf(stderr,"NEXT actual plant effect identity %d type %d expected tick %d actual %d delta %d (no timer write)\n",identity,intent.type,target,e.tick,delta);
                if(delta<-tolerance||delta>tolerance)throw std::runtime_error("actual ordinary plant effect outside selected observation tolerance");
                rt.effectVerifications.erase(intent.request);return false;
            }
            if(now>target+tolerance)throw std::runtime_error("matching actual native plant effect not observed by deadline");
            return true;
        });
        r.effectIntents.erase(it);
    }catch(...){r.effectVerifications.erase(intent.request);throw;}
}
inline void AIce3(int delay){ASetPlantActiveTime(AICE_SHROOM,delay);}
namespace AvZNext {
// Explicit migration for callers that await the actual plant before timing
// verification. Does not reproduce the original limited timer correction.
// Requires a just-planted, uniquely observed ordinary ash and terminal ACK.
namespace Detail {
// Keep the private original correction's ambiguity check strict. A same-tick
// duplicate normal click with a real terminal "seed-not-ready" ACK cannot
// have created a plant; it is not a second competing identity. Other failures,
// missing/mistimed ACKs and cross-tick requests remain ambiguous.
// Ordinary (non-correcting) effect verification keeps its original policy.
template<class Matches>
inline auto SelectOriginalAshPlacement(Runtime& r,Matches&& matches){
    auto& placements=r.recentAshPlacements;
    auto end=placements.end();
    if(std::count_if(placements.begin(),end,matches)==1)
        return std::find_if(placements.begin(),end,matches);
    auto chosen=end;
    for(auto it=placements.begin();it!=end;++it){
        if(!matches(*it)||!it->examined||it->identity<0||!it->previouslyEmpty)continue;
        auto ack=r.receipts.find(it->request);
        if(ack==r.receipts.end()||ack->second.id!=it->request||
           ack->second.result!="planted"||ack->second.observedTick!=it->tick)continue;
        if(chosen!=end)return end;
        chosen=it;
    }
    if(chosen==end)return end;
    for(auto it=placements.begin();it!=end;++it){
        if(it==chosen||!matches(*it))continue;
        auto ack=r.receipts.find(it->request);
        if(it->tick!=chosen->tick||!it->examined||it->identity>=0||
           ack==r.receipts.end()||ack->second.id!=it->request||
           ack->second.result!="seed-not-ready"||ack->second.observedTick!=it->tick)
            return end;
    }
    return chosen;
}
inline bool OriginalAshTimingWire(const Runtime::RecentAshPlacement& intent,int target,bool registerOnly,bool uniqueSelection=false,bool sameFrame=false){
    auto& r=Detail::r();r.requireFrame();
    if(!r.out)throw std::logic_error("original ash timing requires native host");
    *r.out<<(registerOnly?(sameFrame?"ASH_TIMING_REGISTER_SAME ":"ASH_TIMING_REGISTER "):uniqueSelection?"ASH_TIMING_APPLY_UNIQUE ":"ASH_TIMING_APPLY ")
        <<intent.request<<' '<<intent.type<<' '<<intent.row<<' '<<intent.col<<' '<<intent.identity<<' '<<target<<'\n'<<std::flush;
    std::string text,tag,status,extra;long long req;int tick,before,after;
    if(!std::getline(std::cin,text)||text.size()>180)throw std::runtime_error("missing original ash timing result");
    std::istringstream reply(text);
    if(!(reply>>tag>>tick>>req>>status>>before>>after)||reply>>extra||tag!="ASH_TIMING_RESULT"||
       tick!=r.current->tick||req!=intent.request)
        throw std::runtime_error("invalid original ash timing result");
    if(registerOnly){
        if(status!="registered"||before<95||before>100||before!=after)
            throw std::runtime_error("native original ash registration refused");
    }else{
        if(status=="outside-tolerance"&&before==after&&before>=0&&before<=10000&&
           (before<7||before>13)&&tick==target-10){
            std::fprintf(stderr,"NEXT original ash timing: exceeds 3cs, unchanged (countdown %d)\n",before);
            return false;
        }
        if(status!="corrected"||before<7||before>13||after!=10||tick!=target-10)
            throw std::runtime_error("invalid native original ash timer correction proof");
    }
    return true;
}
// Registration reserves only an actual witnessed ordinary placement. It does
// NOT choose the state-2 slot. The private host must resolve that at target-10.
inline const APlant& ObservedAuthorAshIdentity(const Frame& f,APlantType type,int identity) {
    if(!f.originalFullPlantView||identity<0)throw std::logic_error("strict ash requires complete original plant view and placement proof");
    const APlant* candidate=nullptr;
    for(const auto& p:f.originalFullPlants)if(p.Id()==identity){
        if(candidate||p.Type()!=type)throw std::logic_error("strict ash: ambiguous or changed plant identity");
        candidate=&p;
    }
    if(!candidate||candidate->Hp()<=0||candidate->IsSleeping())
        throw std::logic_error("strict ash: missing or inactive source target; no timing correction attempted");
    return *candidate;
}
}
// Compatibility wait for the original converter's two ordinary, immediately
// verified ash timing calls. An attacking Squash may remain in the original
// array before a newly ACKed Ice/Doom in the same legal cell. Keep
// AGetPlantIndex semantics globally; only unmask the exact witnessed ash for
// this wait. The subsequent timing registration revalidates every guard.
inline bool OriginalObservedAshPlacementReady(APlantType type,AGrid cell){
    auto& r=Detail::r();r.requireFrame();
    const int old=AGetPlantIndex(cell.row,cell.col,type);
    if(old>=0)return true; // preserve the old wait/refusal for ordinary cases
    const char* enabled=std::getenv("PVZ_AVZ2_ORIGINAL_ASH_TIMING");
    auto& f=*r.current;
    if(old!=-2||!f.originalFullPlantView||!r.plantEffectsEnabled||!f.plantEffectsAvailable||
       !enabled||std::string_view(enabled)!="1"||
       (type!=ADOOM_SHROOM&&type!=AICE_SHROOM))return false;
    auto at=[&](const APlant& p){return p.Row()==cell.row-1&&p.Col()==cell.col-1;};
    auto first=std::find_if(f.originalFullPlants.begin(),f.originalFullPlants.end(),
        [&](const APlant& p){return at(p)&&!Detail::originalPlantSupportLayer(p.Type());});
    if(first==f.originalFullPlants.end()||first->Type()!=ASQUASH||first->Hp()<=0)return false;
    auto recent=[&](const auto& x){return x.type==type&&x.row==cell.row&&x.col==cell.col&&
        f.tick>x.tick&&f.tick-x.tick<=3;};
    auto selected=Detail::SelectOriginalAshPlacement(r,recent);
    if(selected==r.recentAshPlacements.end())return false;
    const auto& proof=*selected;
    if(!proof.examined||proof.identity<0||!proof.previouslyEmpty)return false;
    const auto* receipt=AvZNext::Ack(proof.request);
    if(!receipt||receipt->result!="planted"||receipt->observedTick!=proof.tick)return false;
    auto uniqueIdentity=[&](const std::vector<APlant>& plants){
        int count=0,id=-1;
        for(const auto& p:plants)if(at(p)&&p.Type()==type){
            ++count;if(p.Hp()>0&&!p.IsSleeping())id=p.Id();
        }
        return count==1&&id==proof.identity;
    };
    return uniqueIdentity(f.plants)&&uniqueIdentity(f.originalFullPlants);
}
inline void VerifyRecentAshEffectImpl(APlantType type,int row,int col,int delay,bool correct,bool strictSelector=false){
    auto& r=Detail::r();r.requireFrame();
    if(!r.plantEffectsEnabled||!r.current->plantEffectsAvailable)
        throw std::logic_error("observed ash verification requires native --plant-effects --exact-sync");
    if(correct){
        const char* enabled=std::getenv("PVZ_AVZ2_ORIGINAL_ASH_TIMING");
        if(!enabled||std::string_view(enabled)!="1"||delay!=100||(type!=ADOOM_SHROOM&&type!=AICE_SHROOM))
            throw std::logic_error("original ash timer correction requires explicit dedicated host and reviewed Doom/Ice delay=100");
    }
    if(!r.ashType(type)||delay<1||delay>1000||r.current->tick>INT_MAX-delay-4||
       row<1||row>r.current->main.Rows()||col<1||col>9)
        throw std::invalid_argument("invalid observed ash verification target");
    auto matches=[&](const auto& x){return x.type==type&&x.row==row&&x.col==col&&
        r.current->tick>x.tick&&r.current->tick-x.tick<=3;};
    const auto end=r.recentAshPlacements.end();
    auto it=correct?Detail::SelectOriginalAshPlacement(r,matches):
        (std::count_if(r.recentAshPlacements.begin(),end,matches)==1?
            std::find_if(r.recentAshPlacements.begin(),end,matches):end);
    if(it==end)
        throw std::logic_error("observed ash requires one recent unambiguous ordinary placement");
    if(!it->examined||it->identity<0)
        throw std::logic_error("recent observed ash identity is unverified or already consumed");
    int currentId=-1,visibleMatches=0;
    for(const auto& p:r.current->plants)if(p.Type()==type&&p.Row()==row-1&&p.Col()==col-1){
        ++visibleMatches;if(p.Hp()>0&&!p.IsSleeping())currentId=p.Id();
    }
    if(visibleMatches!=1||currentId!=it->identity)
        throw std::logic_error("observed ash identity no longer uniquely present");
    const int called=r.current->tick,target=called+delay;
    if(strictSelector){
        const auto* ack=AvZNext::Ack(it->request);
        if(!it->previouslyEmpty||!ack||ack->result!="planted"||ack->observedTick!=it->tick)
            throw std::logic_error("strict ash requires terminal ordinary planted ACK for the selected identity");
        if(it->consumed)throw std::logic_error("strict ash: repeated scheduling semantics not proven");
    }
    if(it->consumed){
        if(correct && it->correctedEpoch==r.current->epoch && it->correctedCall==called &&
           it->correctedTarget==target && r.effectVerifications.contains(it->request))return;
        throw std::logic_error("recent observed ash identity is unverified or already consumed");
    }
    const auto intent=*it;
    if(!r.effectVerifications.insert(intent.request).second)throw std::logic_error("duplicate effect verification");
    try{
        // 0 pending, 1 original correction observed, -1 native refused and did not
        // mutate. Upstream logs out-of-tolerance and continues; it does not abort.
        auto corrected=std::make_shared<int>(0);
        if(correct){
            Detail::OriginalAshTimingWire(intent,target,true);
            AConnect(ANowDelayTime(delay-10),[intent,target,corrected,strictSelector]{
                if(strictSelector){
                    const auto& p=Detail::ObservedAuthorAshIdentity(*Detail::r().current,static_cast<APlantType>(intent.type),intent.identity);
                    if(p.Id()!=intent.identity||p.Row()!=intent.row-1||p.Col()!=intent.col-1)
                        throw std::logic_error("strict ash: upstream selector does not resolve to originally acknowledged plant");
                }
                *corrected=Detail::OriginalAshTimingWire(intent,target,false,strictSelector)?1:-1;
            });
        }
        AConnect(ANowDelayTime(1),[intent,called,target,correct,corrected]() -> bool {
            auto& rt=Detail::r();const int now=rt.current->tick;
            constexpr int tolerance=3;
            if(correct&&*corrected<0){rt.effectVerifications.erase(intent.request);return false;}
            for(const auto& e:rt.current->plantEffects){
                if(e.identity!=intent.identity||e.type!=intent.type||e.row!=intent.row||e.col!=intent.col)continue;
                const int delta=e.tick-target;
                std::fprintf(stderr,"NEXT observed ash effect request %lld identity %d type %d row %d col %d called %d expected %d actual %d delta %d (%s)\n",
                    intent.request,intent.identity,intent.type,intent.row,intent.col,called,target,e.tick,delta,
                    correct?"explicit original bounded correction":"no timer write");
                if(correct&&(!*corrected||e.tick!=target-1||now!=target))
                    throw std::runtime_error("native corrected ash effect not observed on actual target frame");
                if(e.tick<called||delta < -tolerance||delta > tolerance)
                    throw std::runtime_error("observed ash actual effect outside original correction tolerance (no timer write)");
                rt.effectVerifications.erase(intent.request);return false;
            }
            // Native effect events may be delivered in the following frame.
            if(now>target+tolerance)throw std::runtime_error("observed ash exact identity effect missing by deadline");
            return true;
        });
        if(correct){it->correctedEpoch=r.current->epoch;it->correctedCall=called;it->correctedTarget=target;}
        it->consumed=true;
    }catch(...){r.effectVerifications.erase(intent.request);throw;}
}
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
// Same-frame CheckPlant sees an actual owner at t. Register at t+1 only
// with an exact ordinary-card/identity proof and preserve t+100. The native
// controller still owns its original bounded correction and deadline.
inline bool ObserveSameFrameAuthorAsh(APlantType type,int delay){
    auto& rt=Detail::r();rt.requireFrame();
    auto& f=*rt.current;int t=f.tick;long long epoch=f.epoch;
    auto fresh=[&](const auto& v){return v.type==type&&v.tick==t;};
    auto& recent=rt.recentAshPlacements;
    if(std::none_of(recent.begin(),recent.end(),fresh))return false;
    const char* permission=std::getenv("PVZ_AVZ2_ORIGINAL_ASH_TIMING");
    if(!permission||std::string_view(permission)!="1"||delay!=100||t>INT_MAX-104||
       !rt.plantEffectsEnabled||!f.plantEffectsAvailable||!f.originalFullPlantView||
       (type!=AICE_SHROOM&&type!=ADOOM_SHROOM)||std::count_if(recent.begin(),recent.end(),fresh)!=1)
        throw std::logic_error("unreviewed or ambiguous same-tick ash");
    auto intent=*std::find_if(recent.begin(),recent.end(),fresh);
    if(!intent.previouslyEmpty||intent.examined||intent.consumed||intent.request<=0)
        throw std::logic_error("same-tick ash missing unconsumed ordinary card intent");
    auto query=Detail::authorFindPlant(intent.row,intent.col,type);
    if(query.sign<0||query.id<0)throw std::logic_error("same-tick ash missing real held owner");
    intent.identity=query.id;
    const auto& live=Detail::authorPlantValue(epoch,intent.identity,type,intent.row-1,intent.col-1);
    if(live.Hp()<=0||live.IsSleeping()||!rt.effectVerifications.insert(intent.request).second)
        throw std::logic_error("same-tick ash inactive or already scheduled");
    const int goal=t+delay;
    auto verified=std::make_shared<int>(0);
    try{
        AConnect(ANowDelayTime(1),[=](){
            auto& r=Detail::r();const auto* ack=AvZNext::Ack(intent.request);
            if(r.current->epoch!=epoch||r.current->tick!=t+1||!ack||ack->result!="planted"||ack->observedTick!=t)
                throw std::logic_error("same-tick ash not confirmed at next native tick");
            auto it=std::find_if(r.recentAshPlacements.begin(),r.recentAshPlacements.end(),[&](const auto& x){return x.request==intent.request;});
            if(it==r.recentAshPlacements.end()||!it->examined||it->consumed||it->identity!=intent.identity)
                throw std::logic_error("same-tick ash ACK does not prove original owner");
            const auto& p=Detail::ObservedAuthorAshIdentity(*r.current,type,intent.identity);
            if(p.Row()!=intent.row-1||p.Col()!=intent.col-1)throw std::logic_error("same-tick ash owner moved");
            Detail::OriginalAshTimingWire(intent,goal,true,true,true);
            it->consumed=true;*verified=1;
        });
        AConnect(ANowDelayTime(delay-10),[=](){
            auto& r=Detail::r();
            if(*verified!=1||r.current->epoch!=epoch||r.current->tick!=goal-10||!r.out)
                throw std::logic_error("unverified or overdue held ash observation");
            const auto& p=Detail::ObservedAuthorAshIdentity(*r.current,type,intent.identity);
            if(p.Row()!=intent.row-1||p.Col()!=intent.col-1)throw std::logic_error("expired same-tick ash owner");
            if(!Detail::OriginalAshTimingWire(intent,goal,false,true)){
                *verified=-1;r.effectVerifications.erase(intent.request);return;
            }
            *verified=2;
        });
        AConnect(ANowDelayTime(1),[=]() -> bool{
            auto& r=Detail::r();if(*verified<0)return false;
            if(r.current->epoch!=epoch)throw std::logic_error("ash effect epoch changed");
            for(const auto& fx:r.current->plantEffects)if(fx.identity==intent.identity){
                if(*verified!=2||fx.type!=type||fx.row!=intent.row||fx.col!=intent.col||fx.tick!=goal-1||r.current->tick!=goal)
                    throw std::logic_error("same-tick ash native effect mismatched original target");
                r.effectVerifications.erase(intent.request);return false;
            }
            if(r.current->tick>=goal)throw std::logic_error("same-tick ash native effect absent at original target");
            return true;
        });
    }catch(...){rt.effectVerifications.erase(intent.request);throw;}
    return true;
}
#endif
// A late lookup can legitimately become visible only after another original
// slot disappears. Retain proof and schedule the original delayed selection.
// Independently authorized native delayed selection may correct only within 3cs.
inline bool DelayedStrictAuthorObservedAshTime(APlantType type,int delay){
    auto& r=Detail::r();r.requireFrame();auto& f=*r.current;
    const char* enabled=std::getenv("PVZ_AVZ2_ORIGINAL_ASH_TIMING");
    if(!enabled||std::string_view(enabled)!="1"||delay!=100||!r.out||
       f.tick>INT_MAX-100||!r.plantEffectsEnabled||!f.plantEffectsAvailable||!f.originalFullPlantView||
       (type!=AICE_SHROOM&&type!=ADOOM_SHROOM))
       throw std::logic_error("delayed ash requires dedicated original held effects");
    auto eligible=[&](const auto& q){const auto age=f.tick-q.tick;
        if(!(q.type==type&&age>3&&age<=120&&q.examined&&q.previouslyEmpty&&!q.consumed&&q.identity>=0))return false;
        return std::count_if(f.originalFullPlants.begin(),f.originalFullPlants.end(),[&](const APlant& p){
            return p.Id()==q.identity&&p.Type()==q.type&&p.Row()==q.row-1&&p.Col()==q.col-1&&p.Hp()>0&&!p.IsSleeping();
        })==1;};
    auto& placements=r.recentAshPlacements;
    auto it=std::find_if(placements.begin(),placements.end(),eligible);
    if(it==placements.end())return false;
    if(std::count_if(placements.begin(),placements.end(),eligible)!=1)
        throw std::logic_error("delayed ash: ambiguous ordinary placement proof");
    const auto intent=*it;const auto* ack=AvZNext::Ack(intent.request);
    if(!ack||ack->result!="planted"||ack->observedTick!=intent.tick)
        throw std::logic_error("delayed ash: missing terminal planted receipt");
    const auto& p=Detail::ObservedAuthorAshIdentity(f,type,intent.identity);
    if(p.Row()!=intent.row-1||p.Col()!=intent.col-1)
        throw std::logic_error("delayed ash: proved owner moved");
    const long long epoch=f.epoch;const int called=f.tick,goal=called+delay;
    auto wire=[intent,epoch,called,goal](bool registration){
        auto& rt=Detail::r();rt.requireFrame();
        const int now=rt.current->tick;
        if(rt.current->epoch!=epoch||now!=(registration?called:goal-10)||!rt.out)
            throw std::logic_error("delayed ash: stale epoch or due tick");
        *rt.out<<(registration?"ASH_DELAYED_REGISTER ":"ASH_DELAYED_RESOLVE ")
               <<intent.request<<' '<<intent.type<<' '<<intent.row<<' '<<intent.col<<' '
               <<intent.identity<<' '<<goal<<'\n'<<std::flush;
        std::string line,tag,status,extra;long long ep,rid;int at,id,count,after;
        if(!std::getline(std::cin,line)||line.size()>180)throw std::runtime_error("missing delayed ash reply");
        std::istringstream in(line);
        if(!(in>>tag>>ep>>at>>rid>>status>>id>>count>>after)||in>>extra||tag!="ASH_DELAYED_RESULT"||
           ep!=epoch||at!=now||rid!=intent.request)
           throw std::runtime_error("invalid delayed ash reply");
        if(registration){
            if(status!="registered-observation"||id!=intent.identity||count!=-1||after!=-1)
                throw std::runtime_error("delayed ash registration refused");
        }else if(status=="no-candidate"&&id==-1&&count==-1&&after==-1){
            std::fprintf(stderr,"NEXT delayed ash: no state-2 target; no timer write\n");
        }else if(status=="outside-tolerance"&&id>=0&&count>=0&&count<=10000&&count==after&&(count<7||count>13)){
            std::fprintf(stderr,"NEXT delayed ash: exceeds 3cs; no timer write (id %d countdown %d)\n",id,count);
        }else if(status=="corrected"&&id>=0&&count>=7&&count<=13&&after==10){
            return id; // Actual independent selected identity, not the old source.
        }else throw std::runtime_error("invalid delayed ash resolution");
        return -1;
    };
    if(!r.effectVerifications.insert(intent.request).second)throw std::logic_error("delayed ash duplicate");
    try{
        wire(true);it->consumed=true;
        AConnect(ANowDelayTime(delay-10),[wire,intent,goal,epoch]{
            int selected=wire(false);
            if(selected<0){Detail::r().effectVerifications.erase(intent.request);return;}
            AConnect(ANowDelayTime(1),[selected,intent,goal,epoch]() -> bool {
                auto& rt=Detail::r();
                if(rt.current->epoch!=epoch)throw std::logic_error("delayed ash effect epoch changed");
                for(const auto& fx:rt.current->plantEffects)if(fx.identity==selected){
                    if(fx.type!=intent.type||fx.tick!=goal-1||rt.current->tick!=goal)
                        throw std::logic_error("delayed ash actual effect mismatched original target");
                    rt.effectVerifications.erase(intent.request);return false;
                }
                if(rt.current->tick>=goal)throw std::logic_error("delayed ash corrected target effect absent");
                return true;
            });
        });
    }catch(...){r.effectVerifications.erase(intent.request);throw;}
    return true;
}
inline void StrictAuthorObservedAshTime(APlantType type,int delay){
#ifdef PVZ_NEXT_STRICT_AUTHOR_PLANTS
    if(ObserveSameFrameAuthorAsh(type,delay))return;
#endif
    auto& r=Detail::r();r.requireFrame();
    auto proof=Detail::SelectOriginalAshPlacement(r,[&](const auto& x){
        return x.type==type && r.current->tick>x.tick && r.current->tick-x.tick<=3 && !x.consumed;
    });
    if(proof==r.recentAshPlacements.end()||!proof->examined||!proof->previouslyEmpty){
        if(DelayedStrictAuthorObservedAshTime(type,delay))return;
        throw std::logic_error("strict ash: no unambiguous recent placement proof");
    }
    const auto& p=Detail::ObservedAuthorAshIdentity(*r.current,type,proof->identity);
    VerifyRecentAshEffectImpl(type,p.Row()+1,p.Col()+1,delay,true,true);
}
inline void VerifyObservedAshEffect(APlantType type,int row,int col,int delay){
    VerifyRecentAshEffectImpl(type,row,col,delay,false);
}
inline void VerifyObservedAshEffect(APlantType type,AGrid cell,int delay){
    VerifyObservedAshEffect(type,cell.row,cell.col,delay);
}
inline void CorrectOriginalObservedAshEffect(APlantType type,int row,int col,int delay){
    VerifyRecentAshEffectImpl(type,row,col,delay,true);
}
inline void CorrectOriginalObservedAshEffect(APlantType type,AGrid cell,int delay){
    CorrectOriginalObservedAshEffect(type,cell.row,cell.col,delay);
}
// Preserve original integral comparison conversions explicitly for old signed
// loop counters, without changing their types or suppressing compiler warnings.
template<std::integral Size>
constexpr bool LegacyIndexLessThanSize(int index,Size size) noexcept{
    using Promoted=std::common_type_t<decltype(+index),decltype(+size)>;
    return static_cast<Promoted>(index)<static_cast<Promoted>(size);
}
// Requested host policy, not the measured game speed or original TickMs.
inline double RequestedHostPace(){
    auto& r=Detail::r();
    if(!r.scriptPaceEnabled)throw std::logic_error("RequestedHostPace requires --script-pace --exact-sync");
    if(r.started)r.requireFrame();
    return static_cast<double>(r.paceMilli)/1000.0;
}
}
inline void ASetGameSpeed(float speed){
    auto& r=AvZNext::Detail::r();
    if(!r.scriptPaceEnabled)throw std::logic_error("ASetGameSpeed requires host --script-pace --exact-sync; no native game-speed mutation");
    if(r.skipPaceActive)throw std::logic_error("ASetGameSpeed overlaps a current ASkipTick host pace session");
    if(!std::isfinite(speed)||speed<0.05f||speed>10.0f)throw std::invalid_argument("script pace must be within [0.05,10]");
    if(r.started)r.requireFrame();
    r.paceMilli=static_cast<int>(std::lround(speed*1000.f));r.paceDirty=true;
}


// Explicit migration of original SkipTick(predicate[, callback]): only
// the host wall-time ceiling changes, every real native update stays intact.
// No game timer, render-suppression, state rewind or skipped decision frame.
template<class P,class F> requires (std::is_invocable_r_v<bool,P>&&std::is_invocable_v<F>)
inline void ASkipTick(P&& predicate,F&& callback){
    auto& q=AvZNext::Detail::r();
    if(!q.scriptPaceEnabled)throw std::logic_error("ASkipTick requires host --script-pace --exact-sync; no skipped native ticks");
    if(q.started)q.requireFrame();
    if(q.skipPaceActive)throw std::logic_error("overlapping ASkipTick host pace sessions");
    int previous=q.paceMilli;
    auto handle=std::make_shared<AConnectHandle>();
    *handle=AConnect([]{return true;},[p=std::forward<P>(predicate),done=std::forward<F>(callback),handle,previous]()mutable{
        if(p())return;
        handle->Stop();
        auto& r=AvZNext::Detail::r();r.skipPaceActive=false;r.paceMilli=previous;r.paceDirty=true;
        done();
    });
    q.skipPaceActive=true;q.paceMilli=10000;q.paceDirty=true;
}
template<class P> requires std::is_invocable_r_v<bool,P>
inline void ASkipTick(P&& predicate){ASkipTick(std::forward<P>(predicate),[]{});}
inline void ASkipTick(int wave,int time){
    if(wave<1||wave>999||time<-1800||time>30000)throw std::invalid_argument("unsupported SkipTick target");
    ASkipTick([target=ATime(wave,time)]{
        auto status=AvZNext::Detail::r().timeStatus(target);
        if(status==AvZNext::Detail::Runtime::Status::Missed)throw std::runtime_error("SkipTick target not observed exactly");
        return status==AvZNext::Detail::Runtime::Status::Wait;
    });
}



#include "avz_cob_ordinary.h"

// Public original spelling: ACoroutine ACoScript() { ... }
// NEXT coroutine body begins at first observed active frame, not chooser startup.
#define ACoScript() PvzNextScriptCoroutine(); \
    void AScript() { ACoLaunch(PvzNextScriptCoroutine); } \
    ACoroutine PvzNextScriptCoroutine()

#include "avz_cob_repair.h"
#include "avz_maintenance.h"
#include "avz_observed_processor.h"
