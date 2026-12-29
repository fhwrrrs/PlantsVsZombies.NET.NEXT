// Authored native chooser QA, not external script.
#include <avz.h>
#include <cassert>
void AScript(){
    ASelectCards({APUFF_SHROOM,ASUN_SHROOM,AICE_SHROOM,ALILY_PAD,ABLOVER,AFUME_SHROOM,APLANTERN},0);
    AConnect([]{return true;},[id=0LL]()mutable{
        assert(AGetMainObject()->SeedArray().Count()==10);
        assert(AGetSeedIndex(APUFF_SHROOM)==0&&AGetSeedIndex(APLANTERN)==6);
        if(!id){ACard(APUFF_SHROOM,1,4);id=AvZNext::LastRequestId();}
        else if(auto a=AvZNext::Ack(id)){assert(a->result=="planted");AvZNext::RequestStop();}
    });
}
