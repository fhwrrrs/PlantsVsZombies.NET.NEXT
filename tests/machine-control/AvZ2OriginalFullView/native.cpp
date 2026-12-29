#include <avz.h>
#include <cassert>
#include <cstdlib>
void AScript(){
 ASelectCards({APEASHOOTER,ASUNFLOWER,APUFF_SHROOM,ALILY_PAD,AWALL_NUT,APUMPKIN,AICE_SHROOM,AM_ICE_SHROOM,ACOFFEE_BEAN},1);
 AConnect([]{return true;},[count=0,old=std::optional<AZombie>{}]()mutable{
  const auto m=AGetMainObject();const bool fog=std::getenv("QA_FOG_NATIVE")!=nullptr;assert(m->EnemiesHidden()==fog);
  auto privateRows=AvZNext::PrivateCurrentZombieArray();if(privateRows.empty())return;
  assert(m->ZombieArray().Complete()&&m->ZombieTotal()==int(privateRows.size())&&m->ZombieCount()==int(privateRows.size())&&aAliveZombieFilter.Size()==privateRows.size());
  if(old){bool refused=false;try{(void)old->IsExist();}catch(const std::logic_error&){refused=true;}assert(refused);}
  bool offscreen=false;int n=0;for(auto& z:aAliveZombieFilter){
   assert(z.IsExist()&&!z.IsDead()&&!z.IsDisappeared()&&AIsZombieExist(z.Type(),z.Row()+1));
   auto i=std::find_if(privateRows.begin(),privateRows.end(),[&](auto& q){return q.Id()==z.Id();});assert(i!=privateRows.end());
   assert(z.NativeBoardAbscissa()==i->NativeBoardAbscissa()&&z.Abscissa()==i->Abscissa()&&z.Hp()==i->Hp()&&z.Row()==i->Row()&&z.ExistTime()==i->ExistTime()&&z.AtWave()==i->AtWave()&&z.Speed()==i->NativeRelativeSpeed()&&z.Ordinate()==i->Ordinate());
   assert(z.State()==i->State()&&z.StateCountdown()==i->StateCountdown()&&z.SlowCountdown()==i->SlowCountdown()&&z.FreezeCountdown()==i->FreezeCountdown()&&z.FixationCountdown()==i->FixationCountdown());
   assert(z.OneHp()==i->OneHp()&&z.TwoHp()==i->TwoHp()&&z.HurtWidth()==i->HurtWidth()&&z.EffectiveAttackLeft()==i->EffectiveAttackLeft());
   assert(m->ZombieArray().FindById(z.Id())->Id()==z.Id());
   offscreen=offscreen||z.NativeBoardAbscissa()>=800;old.emplace(z);++n;
  }
  assert(offscreen&&n>0);++count;
  std::cerr<<"FULLVIEWQA "<<m->GameClock()<<" "<<n<<" hidden="<<fog<<" offscreen="<<offscreen<<'\n';
  if(count==5)AvZNext::RequestStop();
 });
}
