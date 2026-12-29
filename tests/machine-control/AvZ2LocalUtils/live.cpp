// Self-authored real ordinary fog QA, no original FE code execution.
#include <avz.h>
#include <cassert>
void AScript(){
 static ALogger<AConsole> log;
 ASetInternalLogger(log);
 log.SetLevel({ALogLevel::DEBUG,ALogLevel::WARNING,ALogLevel::ERROR});
 aRandom.SetSeed(42);
 AConnect([]{return true;},[rid=0LL]()mutable{
   if(rid){
     if(auto* r=AvZNext::Ack(rid)){assert(r->result=="planted");log.Debug("confirmed request {}",rid);AvZNext::RequestStop();}
     return;
   }
   assert(AvZNext::Hidden()&&AGetCardIndex(APUFF_SHROOM)==0);
   auto* seed=AGetCardPtr(APUFF_SHROOM);assert(seed&&AIsSeedUsable(seed));
   bool unknown=false;try{(void)AIsZombieExist();}catch(const std::runtime_error&){unknown=true;}assert(unknown);
   std::vector<AGrid> candidates;
   for(AGrid grid:std::initializer_list<AGrid>{{1,4},{1,5},{2,4}})
     if(AGetPlantIndex(grid.row,grid.col)==-1)candidates.push_back(grid);
   if(candidates.empty())throw std::runtime_error("no observed empty QA grid");
   auto grid=aRandom.Choice(candidates);
   log.Debug("ordinary observed choice {}",grid);
   ACard(APUFF_SHROOM,grid.row,grid.col);rid=AvZNext::LastRequestId();
 });
}
