// Self-authored native QA; FE classification input, NOT the original FE strategy.
#include <avz.h>
#include <cassert>
#include <iostream>
void AScript(){
 auto z=AGetZombieTypeList();
 const bool red=z[AGIGA_GARGANTUAR],white=z[AGARGANTUAR],heavy=z[ABUCKETHEAD_ZOMBIE]||z[AFOOTBALL_ZOMBIE],
            vehicle=z[AZOMBONI],balloon=z[ABALLOON_ZOMBIE];
 // Five familiar FE classes from the ordinary preview, not internal future waves.
 const int kind=red?(white||(heavy&&vehicle)?0:1):white?(heavy||vehicle?0:2):heavy?(vehicle?3:2):4;
 const auto copied=kind==0||kind==1?AM_DOOM_SHROOM:AM_ICE_SHROOM;
 // One intentionally QA-safe complete deck includes sun, lily, anti-balloon,
 // puff and a class-dependent imitation; it needn't reproduce FE's deck.
 ASelectCards({APUFF_SHROOM,ASUN_SHROOM,AICE_SHROOM,ALILY_PAD,ABLOVER,AFUME_SHROOM,APLANTERN,APUMPKIN,AWALL_NUT,copied},1);
 std::cerr<<"SELECTQA preview FE class="<<kind<<" balloon="<<balloon<<" imitation="<<copied<<'\n';
 AConnect([]{return true;},[id=0LL,copied]()mutable{
   assert(AvZNext::Hidden()&&AGetMainObject()->Scene()==3&&AGetSeedPtr(copied));
   auto bank=AGetMainObject()->SeedArray();
   assert(bank.Count()==10);
   const auto puff=bank[AGetSeedIndex(APUFF_SHROOM)];
   const auto imitator=bank[AGetSeedIndex(copied)];
   assert(puff.HasCooldownFields()&&imitator.HasCooldownFields()&&imitator.Type()==AIMITATOR);
   if(!id){
       assert(puff.IsUsable()&&puff.CanPickUp());
       std::cerr<<"SELECTQA native puff before active="<<puff.IsUsable()<<" initial="<<puff.InitialCd()<<" elapsed="<<puff.Cd()<<'\n';
       ACard(APUFF_SHROOM,1,4);id=AvZNext::LastRequestId();return;
   }
   if(auto* a=AvZNext::Ack(id)){
       assert(a->result=="planted"&&!puff.IsUsable()&&puff.InitialCd()>0&&puff.Cd()<=puff.InitialCd());
       std::cerr<<"SELECTQA native puff after active="<<puff.IsUsable()<<" initial="<<puff.InitialCd()<<" elapsed="<<puff.Cd()<<" left="<<puff.InitialCd()-puff.Cd()+1<<'\n';
       AvZNext::RequestStop();
   }
 });
}
