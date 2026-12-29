#include <dsl/shorthand.h>
#include <cassert>
void AScript(){
    assert(AvZNext::PrivateStartupRound()==0);
    AvZNext::DeclarePrivateScopedMods(2);
    ASelectCards({APEASHOOTER,ASUNFLOWER,APUFF_SHROOM,ASCAREDY_SHROOM,AFLOWER_POT,AWALL_NUT,APUMPKIN,AM_PUFF_SHROOM,ALILY_PAD},1);
    static const AFodder manual(ASCAREDY_SHROOM);
    static const AFodder imitator(AM_PUFF_SHROOM);
    static const AFodder supportTest(ASUNFLOWER);
    AConnect([]{return true;},[first=0LL,second=0LL,third=0LL,replace=0LL,fourth=0LL,original=-1,replacement=-1]()mutable{
        int t=AGetMainObject()->GameClock();
        if(t==5){
            for(const auto& z:AvZNext::PrivateCurrentZombieArray())std::cerr<<"FODDERQA native zombie "<<z.Type()<<' '<<z.Row()<<' '<<z.Id()<<'\n';
            for(auto& s:aAliveSeedFilter)std::cerr<<"FODDERQA native seed "<<s.CardType()<<' '<<s.InitialCd()<<' '<<s.ObservedBaseRecharge().value_or(-1)<<' '<<s.ObservedCost().value_or(-1)<<' '<<s.CanPickUp()<<'\n';
            for(auto code:AvZNext::Dsl::currentFodderCards())std::cerr<<"FODDERQA auto candidate "<<code<<'\n';
            At(now) C.TriggerBy(AZOMBIE_YETI)(1,1);
            first=AvZNext::LastRequestId();
            assert(first>0);
        }
        if(t==8){
            auto* ack=AvZNext::Ack(first);assert(ack&&ack->result=="planted"&&ack->plantIdentity);
            assert(!AGetPlantPtr(1,9,APUFF_SHROOM));
            std::cerr<<"FODDERQA auto one-tick removed "<<*ack->plantIdentity<<'\n';
        }
        if(t==10){
            At(now) manual(8,2);
            second=AvZNext::LastRequestId();
            assert(second>first);
        }
        if(t==12){
            auto* ack=AvZNext::Ack(second);assert(ack&&ack->result=="planted"&&ack->plantIdentity);
            auto* p=AGetPlantPtr(2,9,ASCAREDY_SHROOM);assert(p&&p->Id()==*ack->plantIdentity);
            original=p->Id();
            std::cerr<<"FODDERQA original identity "<<original<<'\n';
        }
        if(t==14)assert(AvZNext::PriorityShovel(2,9,{ASCAREDY_SHROOM}));
        if(t==16){ACard(AFLOWER_POT,2,9);replace=AvZNext::LastRequestId();}
        if(t==20){
            auto* ack=AvZNext::Ack(replace);assert(ack&&ack->result=="planted");
            auto* p=AGetPlantPtr(2,9,AFLOWER_POT);assert(p&&p->Id()!=original);replacement=p->Id();
            std::cerr<<"FODDERQA replacement survived scheduled removal "<<replacement<<'\n';
        }
        if(t==25){
            At(now) imitator(2,5);third=AvZNext::LastRequestId();
            assert(third>replace);
        }
        if(t==30){
            auto* ack=AvZNext::Ack(third);assert(ack&&ack->result=="planted"&&ack->plantIdentity);
            for(const auto& p:aAlivePlantFilter)assert(p.Id()!=*ack->plantIdentity);
            std::cerr<<"FODDERQA imitator identity removed "<<*ack->plantIdentity<<'\n';
            At(now) supportTest(4,2);fourth=AvZNext::LastRequestId();
        }
        if(t==36){
            auto* ack=AvZNext::Ack(fourth);if(ack)std::cerr<<"FODDERQA support ACK "<<ack->result<<'\n';assert(ack&&ack->result=="planted"&&ack->plantIdentity);
            for(const auto& p:aAlivePlantFilter)assert(p.Id()!=*ack->plantIdentity);
            auto* support=AGetPlantPtr(2,9,AFLOWER_POT);assert(support&&support->Id()==replacement);
            std::cerr<<"FODDERQA removed own plant only; support survived "<<replacement<<'\n';
            AvZNext::RequestStop();
        }
    });
}
