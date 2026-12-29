#include <avz.h>
#include <cassert>
#include <ranges>
#include <numeric>
bool sunflower(APlant* p){return p->Type()==ASUNFLOWER;}
int main(){
    using namespace AvZNext::Detail;
    static_assert(std::ranges::input_range<AAliveFilter<APlant>>);
    std::function<bool(APlant*)> predicate=sunflower;
    AAliveFilter inferred(predicate);
    static_assert(std::same_as<decltype(inferred),AAliveFilter<APlant>>);
    AAliveFilter fp(&sunflower);
    static_assert(std::same_as<decltype(fp),AAliveFilter<APlant>>);
    auto& r=AvZNext::Detail::r();r.runningCallback=true;r.current.emplace();
    auto& f=*r.current;
    f.epoch=7;f.tick=10;f.main=AMainObject(500,10,0,5,false);
    f.plants.emplace_back(11,APEASHOOTER,0,0,300,false);
    f.plants.emplace_back(12,ASUNFLOWER,0,1,300,false);
    f.plants.emplace_back(13,ASUNFLOWER,1,0,300,false);
    f.zombies.emplace_back(21,AZOMBIE,0,700.f,270);
    f.zombies.emplace_back(22,ACONEHEAD_ZOMBIE,1,650.f,270);
    f.seeds.emplace_back(1,-1,false,0);f.seeds.emplace_back(2,ASUNFLOWER,true,0);f.seeds.emplace_back(3,-1,false,0);f.seeds.emplace_back(4,APEASHOOTER,true,0);
    std::vector<int> seedTypes;for(auto& seed:aAliveSeedFilter)seedTypes.push_back(seed.CardType());assert((seedTypes==std::vector<int>{ASUNFLOWER,APEASHOOTER})&&aAliveSeedFilter.Size()==2);
    assert(inferred.Size()==2&&!inferred.Empty()&&fp.Size()==2);
    std::vector<int> outer,inner;
    for(auto& p:aAlivePlantFilter){
        outer.push_back(p.Id());
        assert(aAlivePlantFilter.Size()==3&&!aAlivePlantFilter.Empty());
        for(auto& q:aAlivePlantFilter)inner.push_back(q.Id());
    }
    assert((outer==std::vector<int>{11,12,13}));
    assert((inner==std::vector<int>{11,12,13,11,12,13,11,12,13}));
    auto i=std::ranges::find_if(inferred,[](const APlant& p){return p.Id()==13;});
    assert(i!=inferred.end()&&i->Id()==13);
    auto old=i++;assert(old->Id()==13&&i==inferred.end());
    assert(std::distance(aAlivePlantFilter.begin(),aAlivePlantFilter.end())==3);
    auto stale=aAlivePlantFilter.begin();assert(stale->Id()==11);
    f.tick=11;
    bool staleRejected=false;try{(void)stale->Id();}catch(const std::logic_error&){staleRejected=true;}assert(staleRejected);
    f.main=AMainObject(500,11,0,5,false);
    assert(f.main.ZombieCount()==2&&f.main.ZombieTotal()==2);
    bool unknown=false;try{(void)f.main.ZombieTypeList()[AZOMBIE];}catch(const std::runtime_error&){unknown=true;}assert(unknown);
    std::string preview(33,'?');preview[AZOMBIE]='1';preview[ACONEHEAD_ZOMBIE]='0';setPreviewRoster(preview);
    assert(f.main.ZombieTypeList()[AZOMBIE]&&!f.main.ZombieTypeList()[ACONEHEAD_ZOMBIE]);
    unknown=false;try{(void)f.main.ZombieTypeList()[ABUCKETHEAD_ZOMBIE];}catch(const std::runtime_error&){unknown=true;}assert(unknown);
    f.main=AMainObject(500,11,3,6,true);
    bool hidden=false;try{(void)f.main.ZombieCount();}catch(const std::logic_error&){hidden=true;}assert(hidden);
    hidden=false;try{(void)aAliveZombieFilter.begin();}catch(const std::runtime_error&){hidden=true;}assert(hidden);
    assert(aAlivePlantFilter.Size()==3);
    r.current.reset();r.runningCallback=false;
}
