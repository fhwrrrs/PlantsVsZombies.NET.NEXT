#include <avz.h>
#include <cassert>
#include <cstdlib>
#include <string_view>

namespace {
std::string_view mode;
int t(){return AvZNext::Detail::r().current->tick;}
}
void AScript(){
  const char* raw=std::getenv("QA_ASH_DEEP");
  mode=raw?raw:"normal";
  AConnect(ATime(1,0),[]{
    ACard(AICE_SHROOM,1,1);
    if(mode=="dual")ACard(ADOOM_SHROOM,6,9);
    ACoLaunch([]() -> ACoroutine {
      if(mode=="edge3"||mode=="edge4")co_await (mode=="edge3"?3:4);
      else co_await []{return AvZNext::OriginalObservedAshPlacementReady(AICE_SHROOM,AGrid{1,1});};
      AvZNext::CorrectOriginalObservedAshEffect(AICE_SHROOM,1,1,100);
      if(mode=="dual")AvZNext::CorrectOriginalObservedAshEffect(ADOOM_SHROOM,6,9,100);
    });
  });

  AConnect([]{return true;},[]{
    if(mode=="early-stop" && t()==102)AvZNext::RequestStop();
    if(t()>=205){
      assert(AvZNext::Detail::r().effectVerifications.empty());
      std::fputs("ASH_DEEP_OK\n",stderr);
      AvZNext::RequestStop();
    }
  });
}
