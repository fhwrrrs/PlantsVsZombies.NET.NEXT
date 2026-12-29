#include <dsl/shorthand.h>
#include <cassert>
int main(){
    auto& r=AvZNext::Detail::r();
    ATimeline a=Do {};
    ATimeline b=At(7_cs) a & (a+12_cs);
    assert(b.Entries().size()==2&&b.Entries()[0].offset==7&&b.Entries()[1].offset==19);
    At(1_wave + 3_cs) {At(10_cs) a,At(20_cs) b};
    OnWave(2_3 % 2,5_5 % 1) a | b;
    std::vector<std::pair<int,int>> times;
    for(auto& x:r.connections)times.emplace_back(x->time->wave,x->time->time);
    assert((times==std::vector<std::pair<int,int>>{{1,13},{1,30},{1,42},{2,7},{2,19},{3,0},{5,0}}));
    assert((AvZNext::Dsl::Zombies("普杆舞车豚 丑气矿篮偷 红")==std::vector<int>{0,3,8,12,14,15,16,17,22,20,32}));
    assert(AvZNext::Dsl::Cards("IINAW LPccc").size()==10);
    for(auto x:{"IINN","?","cccccc"}){bool bad=false;try{(void)AvZNext::Dsl::Cards(x);}catch(const std::invalid_argument&){bad=true;}assert(bad);}
    assert(P(slope,2,8.0f,5,8.0f,flat,4,8.0f).Entries().size()==4);
    auto n=r.connections.size();bool duplicate=false;
    try{OnWave(1,1) a;}catch(const std::invalid_argument&){duplicate=true;}assert(duplicate&&r.connections.size()==n);
    bool rejected=false;try{At(1_wave) a-3000_cs;}catch(const std::invalid_argument&){rejected=true;}assert(rejected&&r.connections.size()==n);
}
