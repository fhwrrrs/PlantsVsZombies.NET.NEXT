// Self-authored QA only, not the referenced FE strategy.
#include <avz.h>
#include <cassert>
#include <iostream>
void AScript(){
 auto z=AGetZombieTypeList();
 // These are the six ordinary types relevant to the FE selection decision,
 // not enemy instances, positions, or the hidden allowed/spawn table.
 int bits=0,j=0;for(int type:{4,7,12,16,23,32}){if(z[type])bits|=1<<j;++j;}
 assert(!AvZNext::PreviewZombieType(AZOMBIE_YETI).has_value());
 std::cerr<<"NATIVE PREVIEW SDK mask="<<bits<<'\n';
 long long id=0;
 AConnect([]{return true;},[bits,id]()mutable{
   assert(AvZNext::Hidden()&&AGetMainObject()->Scene()==3);
   int check=0,k=0;for(int type:{4,7,12,16,23,32}){if(AGetZombieTypeList()[type])check|=1<<k;++k;}
   assert(bits==check);
   if(!id){ACard(APUFF_SHROOM,1,4);id=AvZNext::LastRequestId();return;}
   if(const auto* r=AvZNext::Ack(id)){assert(r->result=="planted");AvZNext::RequestStop();}
 });
}
