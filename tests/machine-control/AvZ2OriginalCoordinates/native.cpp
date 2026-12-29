#include <avz.h>
#include <cassert>
#include <iomanip>
void AScript(){aItemCollector.Stop();
    AConnect([]{return true;},[]{
        const bool mapped=std::getenv("QA_ORIGINAL_COORDS")!=nullptr;
        const auto* main=AGetMainObject();
        if(main->PlantArray().Count()<5)return;
        assert(AvZNext::OriginalLawnCoordinatesActive()==mapped);
        const int offset=mapped?AvZNext::OriginalLawnOffset():0;
        const int rawOffset=100; // isolated native test's independent expected fixture configuration
        assert(offset==(mapped?rawOffset:0));
        int scene=main->Scene();int count=0;
        for(int r=1;r<=main->Rows();++r)for(int c=1;c<=9;++c){
            auto p=AGridToCoordinate(r,static_cast<float>(c));
            assert(p.first==80*c+rawOffset-offset);
            int expectedY=(scene==4?110:120)+(r-1)*(scene==0||scene==1?100:85)+(scene==4&&c<=5?(6-c)*20:0);
            assert(p.second==expectedY);
            ++count;
        }
        int checkedPlants=0;
        for(const auto& p:aAlivePlantFilter){
            if(p.Type()!=APEASHOOTER&&p.Type()!=AFLOWER_POT)continue;
            const auto grid=AGridToCoordinate(p.Row()+1,static_cast<float>(p.Col()+1));
            assert(grid.first==p.Abscissa()+40&&p.NativeBoardAbscissa()-p.Abscissa()==offset);
            assert(grid.second==p.Ordinate()+40);
            auto geom=p.ObservedHorizontalDefense();assert(geom&&geom->effectiveDefenseWidth>0);
            ++checkedPlants;
            std::cerr<<"ORIGINPLANT "<<p.Id()<<' '<<p.NativeBoardAbscissa()<<' '<<p.Abscissa()<<' '<<geom->effectiveDefenseLeft<<' '<<geom->effectiveDefenseWidth<<'\n';
        }
        assert(checkedPlants>0);
        if(scene==2){
            auto priv=AvZNext::PrivateCurrentZombieArray();if(priv.size()!=2)return;
            int matches=0;
            for(const auto& z:aAliveZombieFilter){
                auto it=std::find_if(priv.begin(),priv.end(),[&](const auto& x){return z.Id()==x.Id();});
                if(it==priv.end())continue;
                assert(z.NativeBoardAbscissa()==it->NativeBoardAbscissa()&&z.Abscissa()==it->Abscissa());
                assert(z.NativeBoardAbscissa()-z.Abscissa()==static_cast<float>(offset));
                assert(z.EffectiveAttackLeft()==it->EffectiveAttackLeft()&&z.EffectiveHurtLeft()==it->EffectiveHurtLeft());
                assert(z.AttackAbscissa()==it->AttackAbscissa()&&z.AttackWidth()==it->AttackWidth());
                assert(AvZNext::PrivateZombieBodyMax(z)>=z.Hp());
                assert((z.Abscissa()<520.f)==(mapped&&z.Row()==0));
                auto path=AvZNext::EstimatePrivateGroundMotion(z.Id(),20);
                assert(path.size()==21&&path.front()==z.Abscissa());
                std::cerr<<std::setprecision(9)<<"ORIGINZ "<<z.Row()<<' '<<z.Id()<<' '<<z.NativeBoardAbscissa()<<' '<<z.Abscissa()<<' '<<z.EffectiveAttackLeft()<<' '<<z.EffectiveHurtLeft()<<' '<<path.back()<<'\n';
                ++matches;
            }
            assert(matches==2);
        }
        std::cerr<<"ORIGINQA PASS scene="<<scene<<" mapped="<<mapped<<" offset="<<offset<<" centers="<<count<<" plants="<<checkedPlants<<'\n';
        AvZNext::RequestStop();
    });
}
