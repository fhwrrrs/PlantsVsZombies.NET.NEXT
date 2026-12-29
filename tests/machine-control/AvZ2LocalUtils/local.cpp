#include <avz.h>
#include <cassert>
#include <set>
#include <string>
void AScript(){
 AOperation task=[]{};task();
 AGrid g{3,8};APosition p=g;assert(p.row==3&&p.col==8);
 ARandom<> x(999),y(999);std::vector<AGrid> choices{{1,4},{3,8},{5,6}};
 for(int i=0;i<32;++i){auto a=x.Choice(choices),b=y.Choice(choices);assert(a==b&&std::find(choices.begin(),choices.end(),a)!=choices.end());}
 aRandom.SetSeed(91);auto a=aRandom.Choice({1,2,3});aRandom.SetSeed(91);assert(aRandom.Choice({1,2,3})==a);
 bool bad=false;try{(void)aRandom.Choice(std::vector<int>{});}catch(const std::invalid_argument&){bad=true;}assert(bad);
 {
   ALogger<AConsole> logger;ASetInternalLogger(logger);
   logger.SetLevel({ALogLevel::DEBUG,ALogLevel::WARNING,ALogLevel::ERROR});
   logger.Info("FILTERED");
   AGetInternalLogger()->Debug("N {}",g);
   AGetInternalLogger()->Warning("Use PUFF to c({}, {})",1,4);
   AGetInternalLogger()->Debug("{{escaped}} {}","a\nb\033");
   AGetInternalLogger()->Error("{:1000000000}",4);
 }
 // Destroying a selected local logger must not leave a dangling pointer.
 AGetInternalLogger()->Debug("fallback {}",7);
 AGetInternalLogger()->Debug("{}", std::string(5000,'x'));
 for(int i=0;i<4000;++i)AGetInternalLogger()->Debug("bounded {}",i);
 AConnect([]{return true;},[]{
    assert(AGetCardIndex(APUFF_SHROOM)==0);
    auto* s=AGetCardPtr(APUFF_SHROOM);assert(s&&s->CardType()==APUFF_SHROOM);
    assert(AIsZombieExist(AGARGANTUAR,3));
    assert(!AIsZombieExist(ABALLOON_ZOMBIE,3));
    AvZNext::RequestStop();
 });
}
