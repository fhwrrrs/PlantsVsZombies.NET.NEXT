#include <avz.h>
#include <cassert>
#include <cmath>
void AScript(){
    AConnect([]{return true;},[start=-1,paths=std::map<int,std::vector<float>>{},maxima=std::map<int,float>{}]()mutable{
        const int tick=AGetMainObject()->GameClock();auto observed=AvZNext::PrivateCurrentZombieArray();
        if(start<0){
            if(observed.size()<3)return;
            start=tick;
            for(const auto& z:observed){assert(z.Type()==AZOMBONI);assert(z.Row()!=5);
                auto path=AvZNext::EstimatePrivateGroundMotion(z.Id(),820);assert(path.size()==821&&path.front()==z.Abscissa());paths.emplace(z.Id(),std::move(path));maxima.emplace(z.Id(),0.0f);
            }
            assert(paths.size()==3);
        }
        int i=tick-start;assert(i>=0&&i<=820);int seen=0;
        for(const auto& z:observed){auto p=paths.find(z.Id());if(p==paths.end())continue;++seen;
            float error=std::abs(z.Abscissa()-p->second[static_cast<std::size_t>(i)]);maxima[z.Id()]=std::max(maxima[z.Id()],error);
            assert(error<=.15f);if(i%100==0||i==820)std::cerr<<"ZAMBONIQA row="<<z.Row()<<" dt="<<i<<" x="<<z.Abscissa()<<" pred="<<p->second[static_cast<std::size_t>(i)]<<" error="<<error<<'\n';
        }
        assert(seen==3);
        if(i==820){for(auto [id,error]:maxima)std::cerr<<"ZAMBONIQA MAX "<<id<<' '<<error<<'\n';AvZNext::RequestStop();}
    });
}
