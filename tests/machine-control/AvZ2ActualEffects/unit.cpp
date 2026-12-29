#include <avz.h>
#include <cassert>
int main(){
 auto& r=AvZNext::Detail::r();r.current.emplace();r.current->epoch=1;r.current->tick=100;r.runningCallback=true;
 bool disabled=false;try{ASetPlantActiveTime(AICE_SHROOM,298);}catch(const std::logic_error&){disabled=true;}assert(disabled);
 r.plantEffectsEnabled=true;
 bool noIntent=false;try{AIce3(298);}catch(const std::logic_error&){noIntent=true;}assert(noIntent);
 bool badType=false;try{ASetPlantActiveTime(APEASHOOTER,298);}catch(const std::invalid_argument&){badType=true;}assert(badType);
 r.effectIntents.push_back({14,1,1,12,100,1,0});r.effectIntents.push_back({14,2,1,13,100,2,0});
 bool ambig=false;try{AIce3(298);}catch(const std::logic_error&){ambig=true;}assert(ambig&&r.effectVerifications.empty()&&r.connections.empty());
 r.effectIntents.pop_back();AIce3(298);
 assert(r.effectVerifications.contains(1)&&r.effectIntents.empty()&&r.connections.size()==1);
}
