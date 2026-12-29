#include <avz.h>
#include <cassert>
void AScript(){
 AConnect([]{return true;},[]{
  if(auto round=AvZNext::ObservedSurvivalRound()){assert(AGetMainObject()->SurvivalRound()==*round&&*round>=0);}
  else{bool refused=false;try{(void)AGetMainObject()->SurvivalRound();}catch(const std::logic_error&){refused=true;}assert(refused);}
  AvZNext::RequestStop();
 });
}
