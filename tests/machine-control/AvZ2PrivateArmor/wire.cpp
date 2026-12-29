#include <avz.h>
#include <cstdlib>
#include <cassert>
void AScript(){AConnect([]{return true;},[]{
    auto z=AvZNext::PrivateCurrentZombieArray();assert(z.size()==1);
    if(std::getenv("QA_ARMOR_OLD")){bool one=false,two=false;try{(void)z[0].OneHp();}catch(const std::runtime_error&){one=true;}try{(void)z[0].TwoHp();}catch(const std::runtime_error&){two=true;}assert(one&&two);}
    else {assert(z[0].OneHp()==1277&&z[0].TwoHp()==0);}
    AvZNext::RequestStop();
});}
