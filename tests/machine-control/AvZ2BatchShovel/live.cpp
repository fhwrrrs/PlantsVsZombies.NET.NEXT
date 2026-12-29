#include <avz.h>
#include <cassert>
void AScript(){
 AConnect([]{return true;},[ids=std::vector<long long>{}]()mutable{
  if(ids.empty()){
    static_assert(std::same_as<decltype(std::declval<ASeedArray&>()[0]),const ASeed&>);
    static_assert(std::same_as<decltype(std::declval<ASeedArray&&>()[0]),ASeed>);
    auto deck=AGetMainObject()->SeedArray();int slot=AGetSeedIndex(ASUNFLOWER);assert(slot>=0);
    assert(AIsSeedUsable(&deck[slot])==AIsSeedUsable(ASUNFLOWER));
    std::cerr<<"BATCHSHOVELQA original owned seed-array lvalue address agrees with current visible card\n";
    assert(AGetPlantPtr(2,3,AWALL_NUT)&&AGetPlantPtr(2,4,APUMPKIN)&&AGetPlantPtr(2,4,APEASHOOTER)&&AGetPlantPtr(6,2,AGARLIC));
    const auto before=AvZNext::LastRequestId();
    bool refused=false;try{AShovel({{2,3},{99,1}});}catch(const std::invalid_argument&){refused=true;}
    assert(refused&&AvZNext::LastRequestId()==before);
    refused=false;try{AShovel({{2,3},{2,4.5f}});}catch(const std::invalid_argument&){refused=true;}assert(refused&&AvZNext::LastRequestId()==before);
    AShovel({{2,3},{2,4,true},{6,2,AGARLIC}});
    const auto last=AvZNext::LastRequestId();assert(last==before+3);
    for(long long i=before+1;i<=last;++i)ids.push_back(i);
    return;
  }
  for(auto i:ids){auto p=AvZNext::Ack(i);if(!p)return;assert(p->result=="shoveled");}
  assert(!AGetPlantPtr(2,3,AWALL_NUT)&&!AGetPlantPtr(2,4,APUMPKIN)&&AGetPlantPtr(2,4,APEASHOOTER)&&!AGetPlantPtr(6,2,AGARLIC));
  std::cerr<<"BATCHSHOVELQA three ordinary confirmations; inner peashooter preserved; invalid lists emitted zero\n";
  AvZNext::RequestStop();
 });
}
