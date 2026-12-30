#include <avz.h>
#include <cassert>
#include <cstdlib>
// First-party game protocol only: 17 distinct visible sources, runtime bound 16.
void AScript(){
  AConnect(ATime(1,0),[]{
    bool caught=false;
    try{for(auto g:aCobManager.GetList())ACobManager::RawFire(g.row,g.col,2,9);}
    catch(const std::runtime_error&){if(!std::getenv("QA_CAPACITY_DRAIN"))throw;caught=true;}
    assert(caught&&AvZNext::Pending()==16);
  });
  AConnect(ATime(1,1),[]{
    assert(AvZNext::Pending()==0);
    for(long long id=1;id<=16;++id){const auto* a=AvZNext::Ack(id);assert(a&&a->result=="fired");}
    AvZNext::RequestStop();
  });
}
