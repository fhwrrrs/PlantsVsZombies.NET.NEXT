#include <avz.h>
#include <cassert>
#include <climits>
#include <type_traits>
#include <unordered_map>
#include <unordered_set>

static_assert(std::same_as<decltype(&ARangeIn),bool(*)(int,const std::vector<int>&)>);
static_assert(std::three_way_comparable<AGrid>);
static_assert(AGrid{1,2}==AGrid{1,2});
static_assert(AGrid{1,9}<AGrid{2,1});
static_assert(AGrid{2,1}<AGrid{2,2});
static_assert(AGrid{INT_MIN,INT_MAX}<AGrid{0,INT_MIN});
int main(){
    std::unordered_set<AGrid> cells{{1,2},{2,1},{1,2},{2,2},{-1,0},{INT_MIN,INT_MAX}};
    assert(cells.size()==5&&cells.contains(AGrid(1,2))&&!cells.contains(AGrid{1,1}));
    const AGrid original{2,3};const AGrid copied=original;
    assert(std::hash<AGrid>{}(original)==std::hash<AGrid>{}(copied));
    std::unordered_map<AGrid,int> hp;hp[{1,1}]=300;hp[{1,2}]=100;hp[{1,1}]+=20;
    assert(hp.size()==2&&hp.at(AGrid{1,1})==320&&hp.at(AGrid{1,2})==100);
    std::vector<AGrid> grids{{2,1},{1,9},{1,1},{1,9}};
    std::sort(grids.begin(),grids.end());
    assert((grids==std::vector<AGrid>{{1,1},{1,9},{1,9},{2,1}}));
    assert(ARangeIn(3,{3,7,17})&&ARangeIn(7,{3,7,17})&&ARangeIn(17,{3,7,17}));
    assert(!ARangeIn(4,{3,7,17})&&!ARangeIn(5,{3,7,17})&&!ARangeIn(7,{}));
    assert(ARangeIn(-1,{-2,0,-1,-1})&&ARangeIn(INT_MIN,{INT_MAX,INT_MIN}));
    assert(ARangeIn(AGARGANTUAR,{AGARGANTUAR,AGIGA_GARGANTUAR}));
    assert(!ARangeIn(AZOMBIE,{AGARGANTUAR,AGIGA_GARGANTUAR}));
    const std::vector<int> rows{2,5};assert(ARangeIn(5,rows)&&!ARangeIn(4,rows));
}
