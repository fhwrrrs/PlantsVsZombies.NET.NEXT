// Independent local utilities for common AvZ 241030 source spelling.
// No game transport, engine pointers, GUI log sinks or game RNG.
// File logs are explicit per-worker isolated output only.
// Borrowed own snapshot plants can be logged only as public identity labels.
#pragma once
#include <array>
#include <charconv>
#include <cstdlib>
#include <filesystem>
#include <memory>
#include <cstdio>
#include <iterator>
#include <iomanip>
#include <ctime>
#include <locale>
#include <streambuf>
#include <random>
#include <string_view>

// Local-only reproducible random choices. The default seed is deliberately
// stable for NEXT replay; explicit SetSeed changes only this C++ object.
template<class Engine=std::mt19937>
class ARandom {
    Engine engine_{5489u};
    static constexpr std::size_t Bound=4096;
public:
    ARandom()=default;
    explicit ARandom(std::uint32_t seed):engine_(seed){}
    void SetSeed(std::uint32_t seed){engine_.seed(seed);}
    template<class L,class R,class C=std::common_type_t<L,R>>
        requires (std::is_integral_v<C>&&!std::is_same_v<C,bool>)
    C Integer(L l,R r){
        C lo=static_cast<C>(l),hi=static_cast<C>(r);
        if(lo>=hi)throw std::invalid_argument("random range is empty");
        return std::uniform_int_distribution<C>(lo,hi-1)(engine_);
    }
    template<class T=int> auto Integer(T right=std::numeric_limits<T>::max()){return Integer(T{0},right);}
    template<std::forward_iterator Iter> auto Choice(Iter begin,Iter end){
        auto n=std::distance(begin,end);
        if(n<=0||static_cast<std::uintmax_t>(n)>Bound)throw std::invalid_argument("choice range is empty or too large");
        return *std::next(begin,Integer(decltype(n){0},n));
    }
    template<std::forward_iterator Iter> auto Choice(Iter begin,Iter end,std::size_t count){
        using T=std::iter_value_t<Iter>;
        if(count>Bound)throw std::invalid_argument("choice count too large");
        if(std::distance(begin,end)<=0)throw std::invalid_argument("choice range is empty");
        std::vector<T> result;result.reserve(count);
        while(result.size()<count)result.emplace_back(Choice(begin,end));
        return result;
    }
    template<class Range> auto Choice(Range&& r){return Choice(std::begin(r),std::end(r));}
    template<class Range> auto Choice(Range&& r,std::size_t n){return Choice(std::begin(r),std::end(r),n);}
    template<class T> auto Choice(std::initializer_list<T> items){return Choice(items.begin(),items.end());}
    template<class T> auto Choice(std::initializer_list<T> items,int count){
        if(count<0)throw std::invalid_argument("negative choice count");
        return Choice(items.begin(),items.end(),static_cast<std::size_t>(count));
    }
};
inline ARandom<> aRandom;

enum class ALogLevel { INFO, DEBUG, WARNING, ERROR };
struct AConsole {};
struct AFile {};
class AAbstractLogger;
class APlant;
namespace AvZNext::Detail {
inline AAbstractLogger* selectedLogger=nullptr;
std::string logObservedPlant(const APlant* value);
struct ConsoleBudget {
    static constexpr std::size_t MaxLine=512, MaxLines=1024, MaxBytes=256*1024;
    std::size_t lines=0,bytes=0;
};
inline ConsoleBudget consoleBudget,fileBudget;
inline std::size_t fileLogCount=0;
inline void appendLog(std::string& out,std::string_view s){
    for(unsigned char c:s){
        if(out.size()>=ConsoleBudget::MaxLine)break;
        // Strip terminal escapes and newlines from individual log records.
        out.push_back(c<32||c==127?'?':static_cast<char>(c));
    }
}
template<class T> inline constexpr bool UnsupportedLogValue=false;
using TimeManipulator=decltype(std::put_time(static_cast<const std::tm*>(nullptr),static_cast<const char*>(nullptr)));
class BoundedTimeBuffer final:public std::streambuf{
    std::array<char,ConsoleBudget::MaxLine> buffer_{};
public:
    BoundedTimeBuffer(){setp(buffer_.data(),buffer_.data()+buffer_.size());}
    std::string_view written()const noexcept{return {buffer_.data(),static_cast<std::size_t>(pptr()-pbase())};}
};
template<class T> std::string logValue(T&& value){
    using U=std::remove_cvref_t<T>;
    std::string out;
    if constexpr(std::is_same_v<U,AGrid>){
        appendLog(out,"(");appendLog(out,std::to_string(value.row));appendLog(out,", ");
        appendLog(out,std::to_string(value.col));appendLog(out,")");
    }else if constexpr(std::is_same_v<U,APosition>){
        appendLog(out,"(");appendLog(out,std::to_string(value.row));appendLog(out,", ");
        appendLog(out,logValue(value.col));appendLog(out,")");
    }else if constexpr(std::is_same_v<U,ATime>){
        appendLog(out,"[");appendLog(out,std::to_string(value.wave));appendLog(out,", ");
        appendLog(out,std::to_string(value.time));appendLog(out,"]");
    }else if constexpr(std::is_same_v<U,APlant*>||std::is_same_v<U,const APlant*>){
        appendLog(out,logObservedPlant(value));
    }else if constexpr(std::is_same_v<U,TimeManipulator>){
        // The standard put_time manipulator used by original logging scripts
        // is explicit; do not allow arbitrary stream-insertable pointer types.
        BoundedTimeBuffer buf;std::ostream stream(&buf);stream.imbue(std::locale::classic());
        stream<<value;appendLog(out,buf.written());
    }else if constexpr(std::is_same_v<U,std::string>||std::is_same_v<U,std::string_view>){
        appendLog(out,std::string_view(value));
    }else if constexpr(std::is_convertible_v<T,const char*>){
        const char* p=value;
        if(!p)appendLog(out,"(null)");
        else for(std::size_t i=0;i<ConsoleBudget::MaxLine&&p[i];++i)
            appendLog(out,std::string_view(p+i,1));
    }else if constexpr(std::is_same_v<U,bool>){
        appendLog(out,value?"true":"false");
    }else if constexpr(std::is_enum_v<U>){
        return logValue(static_cast<std::underlying_type_t<U>>(value));
    }else if constexpr(std::is_arithmetic_v<U>){
        std::array<char,128> buf{};
        auto res=std::to_chars(buf.data(),buf.data()+buf.size(),value);
        if(res.ec==std::errc{})appendLog(out,std::string_view(buf.data(),res.ptr-buf.data()));
        else appendLog(out,"<number>");
    }else static_assert(UnsupportedLogValue<U>,"local logger accepts primitive values, strings, grids, positions, observed time, standard put_time and current snapshot plant labels");
    return out;
}
template<class... Args> std::string makeLogLine(ConsoleBudget& budget,ALogLevel level,std::string_view fmt,Args&&... args){
    if(budget.lines>=ConsoleBudget::MaxLines||budget.bytes>=ConsoleBudget::MaxBytes)return {};
    static_assert(sizeof...(Args)<=16,"local logger argument bound");
    const std::array<std::string,sizeof...(Args)> values{logValue(std::forward<Args>(args))...};
    constexpr std::array<std::string_view,4> names{"INFO","DEBUG","WARNING","ERROR"};
    std::string text;appendLog(text,"NEXT [");appendLog(text,names.at(static_cast<std::size_t>(level)));appendLog(text,"] ");
    auto prefix=text.size();std::size_t arg=0;bool bad=fmt.size()>ConsoleBudget::MaxLine;
    // Original legacy # and modern {} placeholders, with escaped braces.
    // If modern braces occur, # remains literal; no width/precision/nesting.
    const bool hashStyle=!values.empty()&&fmt.find('{')==std::string_view::npos&&fmt.find('}')==std::string_view::npos;
    for(std::size_t i=0;!bad&&i<fmt.size();++i){
        if(hashStyle&&fmt[i]=='#'){
            if(arg<values.size())appendLog(text,values[arg++]);else bad=true;
        }else if(fmt[i]=='{'||fmt[i]=='}'){
            if(i+1<fmt.size()&&fmt[i+1]==fmt[i]){appendLog(text,fmt.substr(i,1));++i;}
            else if(fmt[i]=='{'&&i+1<fmt.size()&&fmt[i+1]=='}'&&arg<values.size()){
                appendLog(text,values[arg++]);++i;
            }else bad=true;
        }else appendLog(text,fmt.substr(i,1));
    }
    if(bad||arg!=values.size()){text.resize(prefix);appendLog(text,"<unsupported log format>");}
    if(text.size()>=ConsoleBudget::MaxLine)text.resize(ConsoleBudget::MaxLine-1);
    text.push_back('\n');
    if(budget.bytes+text.size()>ConsoleBudget::MaxBytes)return {};
    ++budget.lines;budget.bytes+=text.size();
    return text;
}
}
class AAbstractLogger {
    unsigned levels_=15;
    template<class... Args> void write(ALogLevel level,std::string_view text,Args&&... args){
        unsigned bit=1u<<static_cast<unsigned>(level);
        if(levels_&bit){auto line=AvZNext::Detail::makeLogLine(budget(),level,text,std::forward<Args>(args)...);if(!line.empty())output(line);}
    }
protected:
    virtual AvZNext::Detail::ConsoleBudget& budget(){return AvZNext::Detail::consoleBudget;}
    virtual void output(std::string_view line){std::cerr.write(line.data(),static_cast<std::streamsize>(line.size()));}
public:
    AAbstractLogger()=default;
    AAbstractLogger(const AAbstractLogger&)=delete;
    AAbstractLogger& operator=(const AAbstractLogger&)=delete;
    virtual ~AAbstractLogger(){if(AvZNext::Detail::selectedLogger==this)AvZNext::Detail::selectedLogger=nullptr;}
    void SetLevel(const std::vector<ALogLevel>& levels){
        unsigned next=0;for(auto level:levels){
            auto n=static_cast<unsigned>(level);if(n>=4)throw std::invalid_argument("unknown log level");next|=1u<<n;
        }
        levels_=next;
    }
    template<class... Args> void Info(std::string_view text,Args&&... args){write(ALogLevel::INFO,text,std::forward<Args>(args)...);}
    template<class... Args> void Debug(std::string_view text,Args&&... args){write(ALogLevel::DEBUG,text,std::forward<Args>(args)...);}
    template<class... Args> void Warning(std::string_view text,Args&&... args){write(ALogLevel::WARNING,text,std::forward<Args>(args)...);}
    template<class... Args> void Error(std::string_view text,Args&&... args){write(ALogLevel::ERROR,text,std::forward<Args>(args)...);}
};
template<class Sink> class ALogger;
template<> class ALogger<AConsole>:public AAbstractLogger {};
template<> class ALogger<AFile>:public AAbstractLogger {
    std::string filename_;
    struct Close {void operator()(std::FILE* file)const noexcept{if(file)std::fclose(file);}};
    std::unique_ptr<std::FILE,Close> file_;
    static bool validName(std::string_view name){
        const auto alphaNum=[](unsigned char c){return (c>='0'&&c<='9')||(c>='a'&&c<='z')||(c>='A'&&c<='Z');};
        if(name.empty()||name.size()>64||!alphaNum(static_cast<unsigned char>(name.front())))return false;
        if(!std::all_of(name.begin(),name.end(),[&](unsigned char c){return alphaNum(c)||c=='_'||c=='-'||c=='.';}))return false;
        const auto dot=name.find('.');
        if(dot==std::string_view::npos||dot!=name.rfind('.')||(name.substr(dot)!=".log"&&name.substr(dot)!=".txt"))return false;
        std::string base(name.substr(0,dot));
        for(char& c:base)if(c>='a'&&c<='z')c=static_cast<char>(c-'a'+'A');
        if(base=="CON"||base=="PRN"||base=="AUX"||base=="NUL"||
           (base.size()==4&&(base.starts_with("COM")||base.starts_with("LPT"))&&base[3]>='0'&&base[3]<='9'))return false;
        return true;
    }
    void open(){
        if(file_)return;
        if(!validName(filename_))throw std::invalid_argument("unsafe isolated AFile log name");
#ifdef _WIN32
        const wchar_t* root=_wgetenv(L"PVZ_AVZ2_LOG_DIR");
#else
        const char* root=std::getenv("PVZ_AVZ2_LOG_DIR");
#endif
        if(!root||!*root)throw std::logic_error("AFile requires explicit --file-log-root");
        auto& count=AvZNext::Detail::fileLogCount;
        if(count>=8)throw std::runtime_error("isolated AFile count limit");
        const auto directory=std::filesystem::canonical(std::filesystem::path(root));
        if(!std::filesystem::is_directory(directory))throw std::runtime_error("isolated AFile directory unavailable");
        const auto path=directory/std::filesystem::path(filename_);
        // C11 exclusive creation: never truncate an existing file or follow
        // a final-component symlink. The host makes a fresh private session dir.
#ifdef _WIN32
        file_.reset(_wfopen(path.c_str(),L"wbx"));
#else
        file_.reset(std::fopen(path.c_str(),"wbx"));
#endif
        if(!file_)throw std::runtime_error("isolated AFile creation refused");
        ++count;
    }
protected:
    AvZNext::Detail::ConsoleBudget& budget()override{return AvZNext::Detail::fileBudget;}
    void output(std::string_view line)override{
        open();
        if(std::fwrite(line.data(),1,line.size(),file_.get())!=line.size()||std::fflush(file_.get())!=0)
            throw std::runtime_error("isolated AFile write failed");
    }
public:
    explicit ALogger(std::string filename):filename_(std::move(filename)){}
};

inline AAbstractLogger* AGetInternalLogger(){
    static ALogger<AConsole> fallback;
    auto* ptr=AvZNext::Detail::selectedLogger;return ptr?ptr:&fallback;
}
inline void ASetInternalLogger(AAbstractLogger& logger){AvZNext::Detail::selectedLogger=&logger;}

// Local stable preference ordering: insert the requested targets in their
// supplied order, then preserve the order of every non-target element.
template<class T>
[[nodiscard]] inline std::vector<T> __AMoveToTop(const std::vector<T>& values,const std::vector<T>& targets){
    std::vector<T> result(targets);
    for(const auto& item:values)
        if(std::find(targets.begin(),targets.end(),item)==targets.end())result.push_back(item);
    return result;
}
