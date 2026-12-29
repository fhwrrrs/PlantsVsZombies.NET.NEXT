#include <dsl/shorthand.h>
#include <cassert>
int main(){
    assert(ACobManager::GetRoofFlyTime(1,9)==375&&ACobManager::GetRoofFlyTime(6,8.8f)==375);
    const auto p=P(2,7);
    assert(p.Entries().size()==2&&p.Entries()[0].offset==-387&&p.Entries()[1].offset==-375);
    const auto pp=PP(9.f);assert(pp.Entries()[0].offset==-387&&pp.Entries()[1].offset==-375);
    const auto roof=P(slope,2,7);assert(roof.Entries().size()==1&&roof.Entries()[0].offset==-387);
}
