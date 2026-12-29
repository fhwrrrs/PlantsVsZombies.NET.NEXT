#include <avz.h>
#include <cassert>
int main(){
    auto& rt=AvZNext::Detail::r();
    rt.current.emplace();rt.current->epoch=5;rt.current->tick=1;
    rt.current->seeds.emplace_back(0,ASUNFLOWER,true,0,true,750,750);
    rt.runningCallback=true;
    auto arr=ASeedArray(rt.current->seeds,5,1);
    auto offset=arr+0;
    ASeed* pointer=offset;assert(pointer->Cd()==750);
    rt.current->tick=2;rt.current->seeds.clear();
    rt.current->seeds.emplace_back(0,ASUNFLOWER,false,740,false,750,10);
    assert(pointer->Cd()==10&&pointer->RemainingCooldown()==740&&!(pointer->IsUsable()));
    bool stale=false;try{ASeed* ignored=offset;(void)ignored;}catch(const std::logic_error&){stale=true;}assert(stale);
    rt.current->seeds.clear();rt.current->seeds.emplace_back(0,APEASHOOTER,true,0,true,750,750);
    bool replaced=false;try{(void)pointer->Cd();}catch(const std::logic_error&){replaced=true;}assert(replaced);
    auto changed=ASeedArray(rt.current->seeds,5,2);
    replaced=false;try{ASeed* ignored=changed+0;(void)ignored;}catch(const std::logic_error&){replaced=true;}assert(replaced);
    rt.current->seeds.clear();
    bool absent=false;try{(void)pointer->IsUsable();}catch(const std::logic_error&){absent=true;}assert(absent);
    rt.runningCallback=false;bool outside=false;try{(void)pointer->CanPickUp();}catch(const std::logic_error&){outside=true;}assert(outside);
}
