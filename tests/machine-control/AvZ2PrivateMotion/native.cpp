#include <avz.h>
#include <map>
#include <cassert>
#include <iomanip>
void AScript(){
    AConnect([]{return true;},[start=-1,ids=std::map<int,int>{},paths=std::map<int,std::vector<float>>{},refused=0,bites=0,hpProof=0,eatingRefused=false]()mutable{
        int tick=AGetMainObject()->GameClock();
        auto zs=AvZNext::PrivateCurrentZombieArray();
        if(start<0){
            bool near=std::getenv("PVZ_AVZ_PRIVATE_MOTION_NEAR")!=nullptr;
            for(const auto& z:zs)if(near?(z.Abscissa()>810&&z.Abscissa()<900):z.Abscissa()>1100){
                try{paths.emplace(z.Id(),AvZNext::EstimatePrivateGroundMotion(z.Id(),820));ids.emplace(z.Id(),z.Type());}catch(const std::domain_error&){}
            }
            if(paths.size()!=4){paths.clear();ids.clear();return;}
            start=tick;
            for(const auto& z:zs)if(z.Abscissa()>950&&z.Abscissa()<1050){
                try{(void)AvZNext::EstimatePrivateGroundMotion(z.Id(),20);}catch(const std::domain_error&){++refused;}
            }
        }
        for(const auto& z:zs){
            auto it=paths.find(z.Id());
            if(it!=paths.end()&&tick-start<=820){
                float expected=it->second.at(static_cast<std::size_t>(tick-start));
                std::cerr<<std::setprecision(9)<<"MOTIONQA "<<tick-start<<' '<<z.Id()<<' '<<ids.at(z.Id())<<' '<<z.Abscissa()<<' '<<expected<<'\n';
            }
        }
        if(tick-start<200)for(const auto& p:aAlivePlantFilter)
            if(AvZNext::PrivateRecentlyEaten(p)>0){
                ++bites;
                if(!eatingRefused)for(const auto& z:zs)if(z.Abscissa()>200&&z.Abscissa()<400){
                    try{(void)AvZNext::EstimatePrivateGroundMotion(z.Id(),20);}catch(const std::domain_error&){eatingRefused=true;}
                }
            }
        if(tick-start<200)for(const auto& z:aAliveZombieFilter)
            if(AvZNext::PrivateZombieBodyMax(z)>=z.Hp())++hpProof;
        if(tick-start==820){
            std::cerr<<"MOTIONQA SUM "<<refused<<' '<<bites<<' '<<hpProof<<' '<<eatingRefused<<'\n';
            assert(refused>=2&&bites>0&&hpProof>0&&eatingRefused);
            AvZNext::RequestStop();
        }
    });
}
