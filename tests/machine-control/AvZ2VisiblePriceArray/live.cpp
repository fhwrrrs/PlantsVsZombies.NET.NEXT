#include <avz.h>
#include <cassert>
#include <iostream>
#ifndef QA_FOG
#define QA_FOG 0
#endif
#ifndef QA_PRICE
#define QA_PRICE 1
#endif
void AScript(){
    if constexpr(QA_FOG)aItemCollector.Stop();
    AConnect([]{return true;},[stage=0,prevPrice=-1,id=0LL,snapshot=std::optional<AZombieArray>{},savedSeed=std::optional<ASeed>{},borrowedPrice=static_cast<ASeed*>(nullptr),samples=0,entities=0,attempts=0,retryAt=0,first=false]()mutable{
        const AMainObject* main=AGetMainObject();
        if(!first){
            first=true;
            auto seeds=main->SeedArray();
            for(int i=0;i<seeds.Count();++i){
                auto p=seeds[i];
                if constexpr(QA_PRICE){
                    auto cost=p.ObservedCost();assert(cost&&AGetSeedSunVal(p.CardType())==*cost&&AGetSeedSunVal(p)==*cost&&AGetSeedSunVal(AGetSeedPtr(p.CardType()))==*cost);
                    std::cerr<<"ARRAYQA cost "<<main->GameClock()<<' '<<p.CardType()<<' '<<*cost<<'\n';
                }else{
                    assert(!p.ObservedCost());bool missing=false;try{(void)AGetSeedSunVal(p);}catch(const std::logic_error&){missing=true;}assert(missing);
                }
            }
            auto owned=seeds[0];bool unbound=false;try{(void)AGetSeedSunVal(&owned);}catch(const std::logic_error&){unbound=true;}assert(unbound);
            bool absent=false;try{(void)AGetSeedSunVal(AM_MELON_PULT);}catch(const std::logic_error&){absent=true;}assert(absent);
            bool nullRejected=false;try{(void)AGetSeedSunVal(static_cast<const ASeed*>(nullptr));}catch(const std::invalid_argument&){nullRejected=true;}assert(nullRejected);
            if constexpr(!QA_PRICE){std::cerr<<"ARRAYQA price absent without explicit profile\n";AvZNext::RequestStop();return;}
            if constexpr(!QA_FOG){prevPrice=AGetSeedSunVal(ACOB_CANNON);int slot=AGetSeedIndex(ACOB_CANNON);borrowedPrice=seeds+slot;savedSeed.emplace(seeds[slot]);std::cerr<<"ARRAYQA upgrade before "<<main->GameClock()<<' '<<prevPrice<<'\n';}
        }
        auto z=main->ZombieArray();
        if constexpr(QA_FOG){
            assert(main->EnemiesHidden()&&!z.Complete()&&z.VisibleCount()==0);
            bool hidden=false;try{(void)z.Count();}catch(const std::logic_error&){hidden=true;}assert(hidden);
            bool totalHidden=false;try{(void)main->ZombieTotal();}catch(const std::logic_error&){totalHidden=true;}assert(totalHidden);
            if(main->GameClock()>=3500){std::cerr<<"ARRAYQA fog no complete enemy count "<<main->GameClock()<<'\n';AvZNext::RequestStop();}
            return;
        }
        assert(z.Complete()&&main->ZombieTotal()==z.Count());
        if(z.Count()>0){
            const bool firstEntity=!snapshot;
            if(firstEntity){snapshot.emplace(z);}
            ++samples;entities+=z.Count();
            int i=0;for(auto& item:aAliveZombieFilter){
                auto a=z[i];auto b=z+i;auto found=z.FindById(item.Id());
                assert(a.Id()==item.Id()&&found&&found->Row()==item.Row()&&b->Hp()==item.Hp()&&a.IsExist()&&!a.IsDead()&&!a.IsDisappeared());
                if(firstEntity||main->GameClock()%250==0){std::cerr<<"ARRAYQA zombie "<<main->GameClock()<<' '<<a.Id()<<' '<<a.Type()<<' '<<a.Row()+1<<' '<<a.Hp()<<'\n';}
                ++i;
            }assert(i==z.Count());
        }
        if(stage==0&&AGetSeedPtr(AKERNEL_PULT)->CanPickUp()){ACard(AKERNEL_PULT,2,1);id=AvZNext::LastRequestId();stage++;return;}
        if(stage==1){auto* a=AvZNext::Ack(id);if(!a)return;assert(a->result=="planted");if(AGetSeedPtr(AKERNEL_PULT)->CanPickUp()){ACard(AKERNEL_PULT,2,2);id=AvZNext::LastRequestId();stage++;}return;}
        if(stage==2){auto* a=AvZNext::Ack(id);if(!a)return;assert(a->result=="planted");if(AGetSeedPtr(ACOB_CANNON)->CanPickUp()){
            assert(AGetPlantPtr(2,1,AKERNEL_PULT)&&AGetPlantPtr(2,2,AKERNEL_PULT));
            assert(AGetSeedSunVal(ACOB_CANNON)==prevPrice);
            ACard(ACOB_CANNON,2,1);id=AvZNext::LastRequestId();attempts=1;retryAt=main->GameClock()+15;stage++;
        }return;}
        if(stage==3){auto* a=AvZNext::Ack(id);if(!a)return;
            if((a->result=="occluded"||a->result=="cursor-busy")&&attempts<8){
                if(main->GameClock()>=retryAt&&AGetSeedPtr(ACOB_CANNON)->CanPickUp()){
                    ACard(ACOB_CANNON,2,1);id=AvZNext::LastRequestId();++attempts;retryAt=main->GameClock()+15;
                }
                return;
            }
            assert(a->result=="planted");
            assert(AGetPlantPtr(2,1,ACOB_CANNON));int after=AGetSeedSunVal(ACOB_CANNON);
            assert(after==prevPrice+50&&borrowedPrice&&AGetSeedSunVal(borrowedPrice)==after);
            assert(savedSeed&&savedSeed->ObservedCost()==prevPrice);
            std::cerr<<"ARRAYQA upgrade after "<<main->GameClock()<<' '<<after<<'\n';
            assert(snapshot&&snapshot->Count()>0&&snapshot->FindById((*snapshot)[0].Id()));
            std::cerr<<"ARRAYQA visible sample total "<<samples<<" rows "<<entities<<'\n';
            assert(!snapshot->FindById(2147483647)&&samples>=10&&entities>=samples);
            bool staleLife=false;try{(void)(*snapshot)[0].IsExist();}catch(const std::logic_error&){staleLife=true;}assert(staleLife);
            std::cerr<<"ARRAYQA samples "<<samples<<" entities "<<entities<<" borrowed "<<AGetSeedSunVal(borrowedPrice)<<" owned "<<*savedSeed->ObservedCost()<<'\n';AvZNext::RequestStop();
        }
    });
}
