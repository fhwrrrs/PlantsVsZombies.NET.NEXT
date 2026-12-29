#include <avz.h>
#include <cassert>
int main(){
    std::vector<AZombie> values;
    values.emplace_back(101,AZOMBIE,1,640.f,270);
    values.emplace_back(118,ACONEHEAD_ZOMBIE,2,700.f,270);
    AZombieArray z(values,true);assert(z.Complete()&&z.Count()==2);
    assert((z+1)->Id()==118&&z[0].Id()==101&&z.FindById(118)&&!z.FindById(0));
    values.clear();assert(z.Count()==2&&z[1].Id()==118);
    bool invalid=false;try{(void)z[2];}catch(const std::out_of_range&){invalid=true;}assert(invalid);
    AZombieArray hidden({},false);assert(!hidden.Complete()&&hidden.VisibleCount()==0);
    AZombieArray copied({},false);copied=z;assert(copied.Count()==2&&copied[0].Id()==101);
    copied=std::move(hidden);assert(!copied.Complete());
    bool unknown=false;try{(void)copied.Count();}catch(const std::logic_error&){unknown=true;}assert(unknown);
}
