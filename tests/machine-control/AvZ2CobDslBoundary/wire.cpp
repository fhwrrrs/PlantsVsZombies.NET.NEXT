// Actual SDK DSL dispatch, first-party synthetic five-row board.
#include <dsl/shorthand.h>
#include <cassert>
#include <cstdlib>
void AScript(){
    const std::string mode=std::getenv("QA_COB_DSL");
    if(mode=="invalid"){At(1_wave + 400_cs) P(16,8.87f);}
    else if(mode=="roof"){
        At(1_wave + 400_cs) P(slope,2,8.87f)&P(flat,4,8.87f);
        At(1_wave + 410_cs) Do {assert(AvZNext::Pending()==0);AvZNext::RequestStop();};
    }else{
        At(1_wave + 400_cs) P(12,8.87f);
        At(1_wave + 410_cs) Do {assert(AvZNext::Pending()==0);AvZNext::RequestStop();};
    }
}
