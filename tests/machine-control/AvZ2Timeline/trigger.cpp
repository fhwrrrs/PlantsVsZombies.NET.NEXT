#include <dsl/shorthand.h>
#include <cassert>
int main(){
 auto& r=AvZNext::Detail::r();
 bool locked=false;try{At(1_wave) Trig(true);}catch(const std::logic_error&){locked=true;}
 assert(locked&&r.connections.empty());
#ifdef PVZ_NEXT_VERIFY_DSL_TRIG
 At(1_wave + 401_cs) Trig();
 assert(r.connections.size()==1&&r.connections.front()->time->wave==2&&r.connections.front()->time->time==0);
 r.anchors[1]=1000;r.anchors[2]=1601;
 // Call the independent pure assertion via the stored callback.
 r.connections.front()->invoke();
 r.anchors[2]=1602;bool mismatch=false;
 try{r.connections.front()->invoke();}catch(const std::runtime_error&){mismatch=true;}
 assert(mismatch);
#else
 bool explicitRequired=false;try{At(1_wave) Trig();}catch(const std::logic_error&){explicitRequired=true;}
 assert(explicitRequired&&r.connections.empty());
#endif
}
