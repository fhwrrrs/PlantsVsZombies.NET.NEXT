#include <avz.h>
#include <iostream>
#include <sstream>
#include <string>
using namespace AvZNext;
int main(int argc,char** argv){
 try {
  if(argc!=2)return 9;
  const std::string mode=argv[1];auto& r=Detail::r();r.plantEffectsEnabled=true;
  r.firstActiveScript=[&]{
    r.issued=1;r.serial=1;r.pending.insert(49);
    r.recordEffectCard(AICE_SHROOM,1,9,49);
    AConnect(ANowDelayTime(58),[]{ASetPlantActiveTime(AICE_SHROOM,100);});
  };
  for(int t=1000;t<=1158;++t){
    Detail::Frame f;f.epoch=2;f.tick=t;f.wave=0;f.main=AMainObject(0,t,3,6,false);
    f.plantEffectsAvailable=true;f.originalFullPlantView=true;f.originalPlantLookup=true;
    if(t>1000&&t<=1100){
      f.plants.emplace_back(2251,AICE_SHROOM,0,8,300,false);
      f.originalFullPlants.emplace_back(2251,AICE_SHROOM,0,8,300,false);
    }
    if(t==1001){Receipt a;a.id=49;a.result="planted";a.observedTick=1000;f.acks.push_back(a);}
    if(mode=="noack"&&t==1001)f.acks[0].result="seed-not-ready";
    if(mode=="cross"&&t>=1101)f.epoch=3;
    if(mode=="other"&&t>=1058&&t<=1100){
      f.plants.emplace_back(2252,AICE_SHROOM,1,8,300,false);f.originalFullPlants.emplace_back(2252,AICE_SHROOM,1,8,300,false);
    }
    if(t==1158 && (mode=="corrected"||mode=="bad-effect")){ObservedPlantEffect e;e.sequence=1;e.identity=mode=="corrected"?2252:2251;e.type=14;e.row=2;e.col=9;e.tick=1157;f.plantEffects.push_back(e);}
    r.observe(std::move(f),std::cout);
  }
  if(!r.effectVerifications.empty())throw std::logic_error("unresolved delayed observation");
  std::cout<<"TEST_DONE\n";return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 3;}
}