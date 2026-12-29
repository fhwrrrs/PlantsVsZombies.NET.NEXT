#include <avz.h>
#include <cassert>
#include <limits>
int main(){
 auto& r=AvZNext::Detail::r();
 bool disabled=false;try{ASetGameSpeed(1);}catch(const std::logic_error&){disabled=true;}assert(disabled);
 r.scriptPaceEnabled=true;
 for(float v:{0.f,.049f,10.01f,std::numeric_limits<float>::infinity(),std::numeric_limits<float>::quiet_NaN()}){
   bool invalid=false;try{ASetGameSpeed(v);}catch(const std::invalid_argument&){invalid=true;}assert(invalid);
 }
 ASetGameSpeed(.05f);assert(r.paceMilli==50&&r.paceDirty);
 ASetGameSpeed(10);assert(r.paceMilli==10000);
 r.started=true;bool outside=false;try{ASetGameSpeed(2);}catch(const std::logic_error&){outside=true;}assert(outside);
 r.current.emplace();r.runningCallback=true;ASetGameSpeed(2);assert(r.paceMilli==2000);
}
