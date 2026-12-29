#include <avz.h>
#include <cassert>
#include <cstdlib>
void AScript(){AConnect([]{return true;},[old=std::optional<AZombie>{}]()mutable{
 auto m=AGetMainObject();bool full=std::getenv("QA_FULL_VIEW")!=nullptr;assert(m->EnemiesHidden());
 if(!full){bool refused=false;try{(void)aAliveZombieFilter.Size();}catch(const std::runtime_error&){refused=true;}assert(refused);assert(!m->ZombieArray().Complete());AvZNext::RequestStop();return;}
 auto rows=AvZNext::PrivateCurrentZombieArray();auto a=m->ZombieArray();assert(a.Complete()&&a.Count()==2&&aAliveZombieFilter.Size()==2&&m->ZombieTotal()==2&&m->ZombieCount()==2);
 assert(AIsZombieExist(23,1)&&!AIsZombieExist(12,1)&&AIsZombieExist(12,2));
 if(old){bool rejected=false;try{(void)old->IsExist();}catch(const std::logic_error&){rejected=true;}assert(rejected);}
 for(auto& z:aAliveZombieFilter){assert(z.IsExist()&&!z.IsDead()&&!z.IsDisappeared()&&z.NativeBoardAbscissa()==1100&&z.Abscissa()==963&&z.HasOneHp()&&z.HasTwoHp());assert(a.FindById(z.Id()).has_value());auto i=std::find_if(rows.begin(),rows.end(),[&](auto& v){return z.Id()==v.Id();});assert(i!=rows.end()&&z.Type()==i->Type()&&z.Row()==i->Row()&&z.State()==i->State()&&z.StateCountdown()==i->StateCountdown()&&z.Hp()==i->Hp()&&z.SlowCountdown()==i->SlowCountdown()&&z.OneHp()==i->OneHp()&&z.HurtWidth()==i->HurtWidth()&&z.AtWave()==i->AtWave()&&z.Speed()==i->NativeRelativeSpeed()&&z.Ordinate()==i->Ordinate());}
 if(old)AvZNext::RequestStop();else old.emplace(a[0]);
});}
