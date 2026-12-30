#pragma once
#include "main.h"
using namespace ALiterals;

// Public shorthand parsing implemented independently from the documented
// card/zombie symbols. Unknown tokens and ambiguous duplicate imitators
// fail closed; the existing native chooser and natural roster gates apply.
namespace AvZNext::Dsl {
inline std::vector<char32_t> symbols(std::string_view text){
    if(text.size()>1024)throw std::invalid_argument("shorthand length");
    std::vector<char32_t> out;
    for(std::size_t i=0;i<text.size();){
        const unsigned c=static_cast<unsigned char>(text[i++]);char32_t cp=c;
        if(c>=128){
            unsigned n=c>=0xc2&&c<=0xdf?1:c>=0xe0&&c<=0xef?2:0;
            if(!n||i+n>text.size())throw std::invalid_argument("shorthand UTF-8");
            cp=c&((1u<<(6-n))-1u);
            for(unsigned j=0;j<n;++j){unsigned b=static_cast<unsigned char>(text[i++]);if((b&0xc0)!=0x80)throw std::invalid_argument("shorthand UTF-8");cp=(cp<<6)|(b&63);}
            if((n==1&&cp<0x80)||(n==2&&cp<0x800)||(cp>=0xd800&&cp<=0xdfff))throw std::invalid_argument("shorthand UTF-8");
        }
        if(cp!=U' '&&cp!=U','&&cp!=U';'&&cp!=U'　'&&cp!=U'，'&&cp!=U'；')out.push_back(cp);
    }
    return out;
}
inline int cardSymbol(char32_t c){
    switch(c){
    case U'A':return ACHERRY_BOMB;case U'B':return ABLOVER;
    case U'F':return AFLOWER_POT;case U'G':return AGRAVE_BUSTER;
    case U'I':return AICE_SHROOM;case U'J':return AJALAPENO;case U'K':return ACOFFEE_BEAN;
    case U'L':return ALILY_PAD;case U'M':return APOTATO_MINE;case U'N':return ADOOM_SHROOM;
    case U'P':return APUMPKIN;case U'T':return ATALL_NUT;case U'U':return AUMBRELLA_LEAF;
    case U'W':return ASQUASH;case U'_':return ASPIKEWEED;
    default:throw std::invalid_argument("unknown card shorthand");
    }
}
inline std::vector<int> Cards(std::string_view text,const std::vector<int>& tail={}){
    std::vector<int> result;std::set<int> used;bool imitator=false;
    constexpr std::array filler{APUFF_SHROOM,AFLOWER_POT,ASCAREDY_SHROOM,ASUN_SHROOM,ASUNFLOWER};
    for(char32_t token:symbols(text)){
        int id=-1;
        if(token==U'c'||token==U'C'){
            for(auto candidate:filler)if(!used.count(candidate)){id=candidate;break;}
            if(id<0)throw std::invalid_argument("no remaining ordinary filler card");
        }else{
            id=cardSymbol(token);
            if(used.count(id)){
                if(imitator)throw std::invalid_argument("multiple imitator shorthand");
                id+=AM_PEASHOOTER;imitator=true;
            }
        }
        if(!used.insert(id).second)throw std::invalid_argument("duplicate shorthand");
        result.push_back(id);
    }
    for(int id:tail)result.push_back(id);
    if(result.empty()||result.size()>10)throw std::invalid_argument("shorthand deck size");
    return result;
}
inline int zombieSymbol(char32_t c){
    switch(c){
    case U'普':return 0;case U'旗':return 1;case U'障':return 2;case U'杆':return 3;
    case U'桶':return 4;case U'报':return 5;case U'门':return 6;case U'橄':return 7;
    case U'舞':return 8;case U'潜':return 11;case U'车':return 12;case U'橇':return 13;
    case U'豚':return 14;case U'丑':return 15;case U'气':return 16;case U'矿':return 17;
    case U'跳':return 18;case U'雪':return 19;case U'偷':return 20;case U'梯':return 21;
    case U'篮':return 22;case U'白':return 23;case U'博':return 25;case U'豌':return 26;
    case U'坚':return 27;case U'辣':return 28;case U'枪':return 29;case U'窝':return 30;
    case U'高':return 31;case U'红':return 32;
    default:throw std::invalid_argument("unknown zombie shorthand");
    }
}
inline std::vector<int> Zombies(std::string_view text){
    std::vector<int> result;std::set<int> seen;
    for(auto c:symbols(text)){int id=zombieSymbol(c);if(!seen.insert(id).second)throw std::invalid_argument("duplicate zombie shorthand");result.push_back(id);}
    if(result.empty())throw std::invalid_argument("empty zombie shorthand");
    return result;
}
}
inline void ASelectCards(const std::string& text,const std::vector<int>& extra,int pace=17){
    ASelectCards(AvZNext::Dsl::Cards(text,extra),pace);
}
inline void ASelectCards(const std::string& text,std::initializer_list<int> extra,int pace=17){ASelectCards(text,std::vector<int>(extra),pace);}
inline void ASelectCards(const std::string& text,int pace=17){ASelectCards(text,std::vector<int>{},pace);}
inline void ASetZombies(const std::string& text,ASetZombieMode mode=ASetZombieMode::AVERAGE){ASetZombies(AvZNext::Dsl::Zombies(text),mode);}


// Trigger is explicitly a verification of actual adjacent native anchors.
// The original forced-lock variant is unavailable in ordinary NEXT.
inline ATimeline Trig(bool lock=false){
    if(lock)throw std::logic_error("forced DSL wave-length lock is unsupported");
    return ATimeline::Trigger();
}
#define TrigAt(...) At(__VA_ARGS__) Trig() &

namespace AvZNext::Dsl {
enum class RoofPlane {Slope,Flat};
inline std::vector<int> targetRows(int packed){
    if(packed<1||packed>666666)throw std::invalid_argument("packed cannon rows");
    std::vector<int> rows;
    for(;packed;packed/=10){int row=packed%10;if(row<1||row>6)throw std::invalid_argument("packed cannon row");rows.push_back(row);}
    std::reverse(rows.begin(),rows.end());return rows;
}
inline void targetCheck(float col){
    if(!std::isfinite(col)||col<.5f||col>9.5f)throw std::invalid_argument("cannon target column");
}
inline void fire(const std::vector<int>& rows,float col,std::optional<RoofPlane> roof={}){
    auto* main=AGetMainObject();const bool onRoof=main->Scene()==4;
    // Reject a packed target that cannot exist on this board before issuing
    // any valid prefix. Runtime shortage/rejections remain per-request.
    for(int row:rows)
        if(row<1||row>main->Rows())throw std::invalid_argument("cannon row outside native board");
    ACobManager restricted;
    ACobManager* manager=&aCobManager;
    if(roof){
        if(!onRoof)throw std::logic_error("roof plane used outside a roof battle");
        std::vector<AGrid> cells;
        for(const auto& p:AvZNext::Detail::r().current->plants)if(p.Type()==ACOB_CANNON){
            const bool slope=p.Col()<5;
            if(slope==(*roof==RoofPlane::Slope))cells.emplace_back(p.Row()+1,p.Col()+1);
        }
        restricted.SetList(cells);manager=&restricted;
    }
    for(int row:rows){
        if((onRoof?manager->RoofFire(row,col):manager->Fire(row,col))<0)
            throw std::runtime_error("DSL nominal cannon target has no currently usable source");
    }
}
inline ATimeline impact(std::vector<int> rows,float col,std::optional<RoofPlane> roof={}){
    targetCheck(col);
    // Actual in-engine flat explosion horizon is 375 native ticks; next-frame
    // disappearance is observed at 376. The measured stock empty-target horizon is
    // tested by the real driver. RoofFire itself compensates original
    // nominal roof horizon; real collision can land earlier.
    if(roof)return ATimeline([=]{fire(rows,col,roof);},-387);
    return ATimeline([=]{if(AGetMainObject()->Scene()==4)fire(rows,col);},-387)&
           ATimeline([=]{if(AGetMainObject()->Scene()!=4)fire(rows,col);},-375);
}
}
inline constexpr auto slope=AvZNext::Dsl::RoofPlane::Slope;
inline constexpr auto flat=AvZNext::Dsl::RoofPlane::Flat;
inline ATimeline P(int rows,float col){return AvZNext::Dsl::impact(AvZNext::Dsl::targetRows(rows),col);}
inline ATimeline P(AvZNext::Dsl::RoofPlane plane,int rows,float col){return AvZNext::Dsl::impact(AvZNext::Dsl::targetRows(rows),col,plane);}
template<class... Rest> requires (sizeof...(Rest)>0)
ATimeline P(int rows,float col,Rest... rest);
template<class... Rest> requires (sizeof...(Rest)>0)
ATimeline P(AvZNext::Dsl::RoofPlane plane,int rows,float col,Rest... rest);
template<class... Rest> requires (sizeof...(Rest)>0)
ATimeline P(int rows,float col,Rest... rest){return P(rows,col)&P(rest...);}
template<class... Rest> requires (sizeof...(Rest)>0)
ATimeline P(AvZNext::Dsl::RoofPlane plane,int rows,float col,Rest... rest){return P(plane,rows,col)&P(rest...);}
inline ATimeline PP(float col=9.f){
    AvZNext::Dsl::targetCheck(col);
    auto rows=[] {return std::vector<int>{2,AGetMainObject()->Rows()==6?5:4};};
    return ATimeline([=]{if(AGetMainObject()->Scene()==4)AvZNext::Dsl::fire(rows(),col);},-387)&
           ATimeline([=]{if(AGetMainObject()->Scene()!=4)AvZNext::Dsl::fire(rows(),col);},-375);
}
template<class... Rest> ATimeline PP(int rows,float col,Rest... rest){return P(rows,col,rest...);}
template<int delay=110,class... Args> ATimeline D(Args... args){return P(args...)+delay;}
template<int delay=110,class... Args> ATimeline DD(Args... args){return PP(args...)+delay;}

// Natural in-engine ash effect horizon for ordinary cherry/jalapeno: 99 ticks;
// next-frame death is observed at +100. Squash remains conditional/nominal.
inline ATimeline A(int row,float col){return Card(ACHERRY_BOMB,row,col)-99;}
inline ATimeline J(int row,float col){return Card(AJALAPENO,row,col)-99;}
inline ATimeline W(int row,float col){return Card(ASQUASH,row,col)-182;}

#include "native_mushroom.h"
#include "native_fodder.h"
