#include <avz.h>
#include <cassert>
void AScript(){
    bool denied=false;
    try{(void)AvZNext::ConfirmedCard(ASUNFLOWER,2,3);}catch(const std::logic_error&){denied=true;}
    assert(denied);
    AConnect([]{return true;},[]{
        assert(AvZNext::ConfirmedCard(ASUNFLOWER,2,3));
        auto a=AvZNext::Ack(AvZNext::LastRequestId());
        assert(a&&a->result=="planted"&&a->observedTick==5&&!a->plantIdentity);
        assert(!AvZNext::ConfirmedCard(1,2,4));
        a=AvZNext::Ack(AvZNext::LastRequestId());
        assert(a&&a->result=="seed-not-ready"&&a->observedTick==5&&!a->plantIdentity);
        assert(!AvZNext::Pending());
        AvZNext::RequestStop();
    });
}
