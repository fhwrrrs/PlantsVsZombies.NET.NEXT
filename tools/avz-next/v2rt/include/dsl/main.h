#pragma once
#include <avz.h>
#include <iostream>
#include <string_view>
// Independently implemented public timeline value model. No original DSL
// implementation, process addresses, forced waves, or guessed future anchors.
namespace AvZNext::Dsl {
inline int add(int a,int b){
    const auto v=static_cast<long long>(a)+b;
    if(v<-30000||v>30000)throw std::out_of_range("timeline offset");
    return static_cast<int>(v);
}
inline ATime shift(ATime t,int relative){
    if(t.observedDeadline){
        auto next=*t.observedDeadline+relative;
        if(next<0||next>INT_MAX)throw std::out_of_range("timeline observed deadline");
        t.observedDeadline=next;
    }
    if(t.time!=INT_MIN)t.time=add(t.time,relative);
    return t;
}
}
class ATimeline {
public:
    struct Entry {int offset;std::function<void()> action;bool verifyTrigger=false;};
private:
    std::vector<Entry> values_;
    void append(const ATimeline& other){
        if(values_.size()+other.values_.size()>256)throw std::length_error("timeline entry limit");
        values_.insert(values_.end(),other.values_.begin(),other.values_.end());
    }
public:
    ATimeline()=default;
    explicit ATimeline(std::function<void()> action,int offset=0):values_{{offset,std::move(action)}}{
        if(!values_[0].action)throw std::invalid_argument("empty timeline operation");
    }
    static ATimeline Trigger(){ATimeline t;t.values_.push_back({0,{},true});return t;}
    ATimeline(std::initializer_list<ATimeline> list){for(const auto& t:list)append(t);}
    const std::vector<Entry>& Entries()const noexcept{return values_;}
    ATimeline Shifted(int offset)const{
        auto copy=*this;
        for(auto& e:copy.values_)e.offset=AvZNext::Dsl::add(e.offset,offset);
        return copy;
    }
    friend ATimeline operator&(ATimeline a,const ATimeline& b){a.append(b);return a;}
    friend ATimeline operator+(ATimeline a,const ATimeline& b){return std::move(a)&b;}
    friend ATimeline operator+(const ATimeline& a,int offset){return a.Shifted(offset);}
    friend ATimeline operator+(int offset,const ATimeline& a){return a.Shifted(offset);}
    friend ATimeline operator-(const ATimeline& a,int offset){
        if(offset==INT_MIN)throw std::invalid_argument("timeline offset");
        return a.Shifted(-offset);
    }
};
namespace AvZNext::Dsl {
struct Range {
    int first,last,step=1,phase=0;
    Range operator%(int p)const{if(p<1||p>256)throw std::invalid_argument("timeline phase");auto r=*this;r.phase=p;return r;}
};
inline Range range(int first,int last,int step=1){
    if(first<1||last<first||last>999||step<1||step>999)throw std::invalid_argument("wave range");
    return {first,last,step,0};
}
inline Range asRange(int wave){return range(wave,wave);}
inline Range asRange(Range r){return r;}
inline Range asRange(ATime t){if(t.time!=0||t.observedDeadline)throw std::invalid_argument("wave selection requires wave start");return range(t.wave,t.wave);}
struct Cycle {std::vector<ATimeline> entries;};
inline Cycle operator|(const ATimeline& left,const ATimeline& right){return {{left,right}};}
inline Cycle operator|(Cycle a,const ATimeline& b){
    if(a.entries.size()>=256)throw std::length_error("timeline cycle");
    a.entries.push_back(b);return a;
}
struct Work {ATime time;std::function<void()> action;};
inline void install(const std::vector<Work>& work){
    auto& rt=Detail::r();
    if(work.size()>256)throw std::length_error("timeline bind limit");
    std::vector<Work> pending,immediate;
    for(const auto& w:work){
        auto t=w.time;
        if(!t.observedDeadline&&(t.wave<1||t.wave>999||t.time<-1800||t.time>30000))
            throw std::invalid_argument("timeline native schedule bounds");
        if(rt.runningCallback){
            auto status=rt.timeStatus(t);
            if(status==Detail::Runtime::Status::Missed)throw std::logic_error("timeline target already missed");
            if(status==Detail::Runtime::Status::Due){immediate.push_back(w);continue;}
        }else if(t.observedDeadline)throw std::logic_error("observed relative timeline requires active frame");
        pending.push_back(w);
    }
    std::erase_if(rt.connections,[](const auto& c){return c->stopped;});
    if(pending.size()+rt.connections.size()>256)throw std::length_error("timeline native connection limit");
    std::vector<ATimeConnectHandle> handles;
    try{for(const auto& w:pending)handles.push_back(AConnect(w.time,w.action));}
    catch(...){for(auto& h:handles)h.Stop();throw;}
    for(const auto& w:immediate)w.action();
}
inline void append(std::vector<Work>& work,ATime base,const ATimeline& t){
    if(work.size()+t.Entries().size()>256)throw std::length_error("timeline bind limit");
    for(const auto& e:t.Entries()){
        auto scheduled=shift(base,e.offset);
        if(!e.verifyTrigger){work.push_back({scheduled,e.action});continue;}
#ifdef PVZ_NEXT_VERIFY_DSL_TRIG
        if(scheduled.observedDeadline||scheduled.wave<1||scheduled.wave>=999)
            throw std::invalid_argument("native trigger verification needs absolute wave activation");
        const int wave=scheduled.wave,expected=add(std::max(scheduled.time,401),200);
        work.push_back({ATime(wave+1,0),[wave,expected]{
            Detail::verifyObservedWaveLength(wave,expected);
        }});
#else
        throw std::logic_error("Trig requires explicit PVZ_NEXT_VERIFY_DSL_TRIG native verification port; no forced/assumed wavelength");
#endif
    }
}
struct RelativeBinder{
    int offset;
    ATimeline operator<<=(ATimeline timeline)const{return timeline.Shifted(offset);}
    template<class F> requires std::invocable<F&> ATimeline operator<<=(F&& f)const{return (*this)<<=ATimeline(Detail::wrap(std::forward<F>(f)));}
};
struct AbsoluteBinder{
    ATime base;
    void operator<<=(ATimeline timeline)const{std::vector<Work> w;append(w,base,timeline);install(w);}
    template<class F> requires std::invocable<F&> void operator<<=(F&& f)const{(*this)<<=ATimeline(Detail::wrap(std::forward<F>(f)));}
};
struct WaveBinder{
    std::vector<Range> ranges;
    void operator<<=(const Cycle& cycle)const{
        if(cycle.entries.empty())throw std::invalid_argument("empty timeline cycle");
        int phase=1;std::set<int> waves;std::vector<Work> w;
        for(const auto& r:ranges){
            if(r.phase)phase=r.phase;
            for(int wave=r.first;wave<=r.last;wave+=r.step){
                if(!waves.insert(wave).second)throw std::invalid_argument("duplicate timeline wave");
                append(w,ATime(wave,0),cycle.entries[static_cast<std::size_t>((phase-1)%cycle.entries.size())]);
                ++phase;
            }
        }
        install(w);
    }
    void operator<<=(const ATimeline& t)const{(*this)<<=Cycle{{t}};}
    template<class F> requires std::invocable<F&> void operator<<=(F&& f)const{(*this)<<=ATimeline(Detail::wrap(std::forward<F>(f)));}
};
struct OperationBinder{
    template<class F> ATimeline operator<<=(F&& f)const{
        return ATimeline(Detail::wrap(std::forward<F>(f)));
    }
};
struct NowToken{};
inline constexpr NowToken now{};
inline ATime operator+(NowToken,int offset){return ANowDelayTime(offset);}
inline ATime operator+(int offset,NowToken){return ANowDelayTime(offset);}
inline ATime operator+(ATime t,int offset){return shift(t,offset);}
inline ATime operator+(int offset,ATime t){return shift(t,offset);}
inline ATime operator-(ATime t,int offset){if(offset==INT_MIN)throw std::invalid_argument("time offset");return shift(t,-offset);}
inline RelativeBinder makeAt(int t){return {t};}
inline AbsoluteBinder makeAt(ATime t){return {t};}
inline AbsoluteBinder makeAt(NowToken){return {ANowDelayTime(0)};}
inline WaveBinder makeAt(Range r){return {{r}};}
template<class... T> WaveBinder onWave(T... values){return {{asRange(values)...}};}
template<class... T> WaveBinder makeAt(Range r,T... rest){return onWave(r,rest...);}
template<class... T> requires (sizeof...(T)>0) WaveBinder makeAt(ATime t,T... rest){return onWave(t,rest...);}
inline WaveBinder makeAt(WaveBinder b){return b;}
}
namespace ALiterals {
constexpr int operator""_cs(unsigned long long t){
    if(t>30000)throw std::out_of_range("centiseconds");
    return static_cast<int>(t);
}
inline ATime operator""_wave(unsigned long long wave){
    if(wave<1||wave>999)throw std::out_of_range("wave literal");
    return {static_cast<int>(wave),0};
}
#define NEXT_RANGE_LITERAL(N) \
inline AvZNext::Dsl::Range operator""_##N(unsigned long long first){if(first>999)throw std::out_of_range("wave literal");return AvZNext::Dsl::range(static_cast<int>(first),N);} \
inline AvZNext::Dsl::Range operator""_##N##_wave(unsigned long long first){if(first>999)throw std::out_of_range("wave literal");return AvZNext::Dsl::range(static_cast<int>(first),N);}
NEXT_RANGE_LITERAL(1) NEXT_RANGE_LITERAL(2) NEXT_RANGE_LITERAL(3) NEXT_RANGE_LITERAL(4)
NEXT_RANGE_LITERAL(5) NEXT_RANGE_LITERAL(6) NEXT_RANGE_LITERAL(7) NEXT_RANGE_LITERAL(8)
NEXT_RANGE_LITERAL(9) NEXT_RANGE_LITERAL(10) NEXT_RANGE_LITERAL(11) NEXT_RANGE_LITERAL(12)
NEXT_RANGE_LITERAL(13) NEXT_RANGE_LITERAL(14) NEXT_RANGE_LITERAL(15) NEXT_RANGE_LITERAL(16)
NEXT_RANGE_LITERAL(17) NEXT_RANGE_LITERAL(18) NEXT_RANGE_LITERAL(19) NEXT_RANGE_LITERAL(20)
#undef NEXT_RANGE_LITERAL
}
using AvZNext::Dsl::operator+;
using AvZNext::Dsl::operator-;
using AvZNext::Dsl::operator|;
using AvZNext::Dsl::now;
template<class... T> AvZNext::Dsl::WaveBinder AWave(T... t){return AvZNext::Dsl::onWave(t...);}
// Public grammar deliberately stops at ordinary current-time scheduling.
#define At(...) ::AvZNext::Dsl::makeAt(__VA_ARGS__) <<=
#define OnWave(...) ::AvZNext::Dsl::onWave(__VA_ARGS__) <<=
#define Do ::AvZNext::Dsl::OperationBinder{} <<= [=]()
#define CoDo ::AvZNext::Dsl::OperationBinder{} <<= [=]() -> ACoroutine
inline ATimeline Card(APlantType type,int row,float col){return ATimeline([=]{ACard(type,row,col);});}
inline ATimeline Card(APlantType type,const std::vector<AGrid>& cells){return ATimeline([=]{ACard(type,cells);});}
inline ATimeline Shovel(int row,int col){return ATimeline([=]{AShovel(row,col);});}
inline ATimeline Shovel(int row,int col,APlantType type){
    return ATimeline([=]{if(AvZNext::Detail::PublicPlantPtr(row,col,type))AShovel(row,col,type);});
}
inline void AConnect(ATime base,const ATimeline& t){AvZNext::Dsl::makeAt(base)<<=t;}
