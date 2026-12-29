#pragma once
// Opt-in source port for bounded, explicitly scoped AvZ1 time operations.
// This is an independent scheduler over observed NEXT battle frames, not a
// native original queue, memory pointer, or timing mutation.
namespace AvZ::Port::ScopedQueue {
inline constexpr int unknownTime=-65535;
inline constexpr std::size_t maxOperations=4096;
inline constexpr unsigned maxCallbacksPerTick=64;
struct Item { ATime when; AOperation invoke; };
inline std::optional<ATime> cursor;
inline bool inserted=true;
inline std::vector<Item> queue;
inline unsigned callbacksThisTick=0;
inline unsigned callDepth=0;
inline long long budgetFrame=-1;
inline std::size_t cancelled=0;
inline auto& runtime(){return AvZNext::Detail::r();}
inline void requireHooks(){
    if(!AvZNext::Detail::fightHooksEnabled)
        throw std::logic_error("legacy scoped time queue requires negotiated fight hooks");
    if(runtime().stop)throw std::logic_error("legacy scoped time queue is stopping");
}
inline int now(int wave){
    if(wave<1||wave>20)throw std::invalid_argument("legacy queue wave outside 1..20");
    if(!runtime().runningCallback)return unknownTime;
    const int n=ANowTime(wave);
    return n==INT_MIN?unknownTime:n;
}
inline void set(int time,int wave){
    requireHooks();
    if(!inserted)throw std::logic_error("legacy queue cannot SetTime in direct scope");
    if(runtime().runningCallback&&!callDepth)
        throw std::logic_error("legacy queue SetTime outside owned operation; use explicit direct guard");
    if(wave<1||wave>20||(time!=unknownTime&&(time<-1800||time>30000)))
        throw std::invalid_argument("legacy queue time outside migration range");
    cursor=ATime(wave,time);
}
// A queued callback cannot accidentally use the registration cursor left by
// another script callback. An immediate nested operation restores its caller.
class CursorScope {
    std::optional<ATime> saved_=cursor;
    bool inserted_=inserted;
public:
    explicit CursorScope(bool fresh){++callDepth;if(fresh){cursor.reset();inserted=true;}}
    CursorScope(const CursorScope&)=delete;
    CursorScope& operator=(const CursorScope&)=delete;
    ~CursorScope(){cursor=saved_;inserted=inserted_;--callDepth;}
};
inline void call(AOperation& invoke,bool fresh){
    runtime().requireFrame();
    if(budgetFrame!=runtime().frameSerial){
        budgetFrame=runtime().frameSerial;callbacksThisTick=0;
    }
    if(callbacksThisTick>=maxCallbacksPerTick)
        throw std::runtime_error("legacy scoped queue per-tick callback limit");
    ++callbacksThisTick;
    CursorScope scope(fresh);
    invoke();
}
inline void submit(AOperation invoke){
    requireHooks();
    if(!invoke)throw std::invalid_argument("empty legacy operation");
    if(!inserted){
        if(!runtime().runningCallback)throw std::logic_error("direct legacy queue operation needs an active frame");
        call(invoke,false);return;
    }
    if(runtime().runningCallback&&!callDepth)
        throw std::logic_error("legacy queue submission outside owned operation; use explicit direct guard");
    if(!cursor||cursor->time==unknownTime)
        throw std::logic_error("explicit non-sentinel scoped legacy SetTime required");
    const ATime when=*cursor;
    // The native lead observation, not a guessed declared wavelength, is the
    // only timing evidence. No early negative cross-wave translations.
    const int earliest=when.wave==1?-1800:(when.wave%10==0?-750:-200);
    if(when.time<earliest)
        throw std::invalid_argument("legacy queue early negative cross-wave time needs a separately verified mapping");
    if(runtime().runningCallback){
        const auto s=runtime().timeStatus(when);
        using Status=AvZNext::Detail::Runtime::Status;
        if(s==Status::Missed)throw std::runtime_error("legacy queue refuses past operation");
        if(s==Status::Due){call(invoke,false);return;}
    }
    if(queue.size()>=maxOperations)throw std::runtime_error("legacy scoped queue capacity");
    queue.push_back({when,std::move(invoke)});
}
inline void runDue(){
    using Status=AvZNext::Detail::Runtime::Status;
    // A missed item is evidence of a failed migration; don't send later input.
    unsigned initiallyDue=0;
    for(const auto& item:queue){
        const auto status=runtime().timeStatus(item.when);
        if(status==Status::Missed)
            throw std::runtime_error("legacy queued operation missed its actual observed tick");
        if(status==Status::Due)++initiallyDue;
    }
    const unsigned already=budgetFrame==runtime().frameSerial?callbacksThisTick:0;
    if(initiallyDue>maxCallbacksPerTick-already)
        throw std::runtime_error("legacy scoped queue per-tick callback limit");
    while(!runtime().stop){
        const auto it=std::find_if(queue.begin(),queue.end(),[](const auto& item){
            return runtime().timeStatus(item.when)==Status::Due;
        });
        if(it==queue.end())break;
        // Remove before invoking: nested submissions cannot invalidate a live
        // iterator or duplicate the current operation.
        auto invoke=std::move(it->invoke);
        queue.erase(it);
        call(invoke,true);
    }
}
inline void discard(){
    cancelled+=queue.size();queue.clear();cursor.reset();inserted=true;
}
class QueueHook final : public AOrderedStateHook<-100> {
    void _BeforeScript() override{discard();cancelled=0;budgetFrame=-1;callbacksThisTick=0;}
    void _BeforeTick() override{runDue();if(runtime().stop)discard();}
    void _ExitFight() override{discard();}
};
inline QueueHook hook;
} // namespace AvZ::Port::ScopedQueue
