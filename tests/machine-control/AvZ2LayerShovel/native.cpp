#include <avz.h>
#include <cassert>
#include <iostream>
namespace {int stage=0,tick=0,peaA=0,shellB=0,peaC=0;}
void AScript(){
    aItemCollector.Stop();
    AConnect([]{return true;},[]{
        auto* main=AGetMainObject();
        assert(main->Wave()==ANowWave());
        int now=main->GameClock();
        if(stage&&now<tick+3)return;
        auto pea=[](int c){return AGetPlantPtr(2,c,APEASHOOTER);};
        auto shell=[](int c){return AGetPlantPtr(2,c,APUMPKIN);};
        if(!stage){
            if(!pea(4)||!shell(4)||!pea(5)||!shell(5)||!pea(6))return;
            peaA=pea(4)->Id();shellB=shell(5)->Id();peaC=pea(6)->Id();
            auto a=main->PlantArray();auto indices=AGetPlantIndices({{2,4},{2,5},{2,6}},APUMPKIN);
            assert(indices[0]>=0&&indices[1]>=0&&indices[2]==-1);
            assert(a[indices[0]].Id()==shell(4)->Id()&&a[indices[1]].Id()==shellB);
            assert(a.Count()>=5);
            auto* p=pea(4);auto pos=p->ObservedPosition();assert(pos&&p->Abscissa()==pos->first&&p->Ordinate()==pos->second);
            bool refused=false;try{(void)a[-1];}catch(const std::out_of_range&){refused=true;}assert(refused);
            AShovel(2,4,true);
        }else if(stage==1){
            assert(!shell(4)&&pea(4)&&pea(4)->Id()==peaA);
            AShovel(2,5,false);
        }else if(stage==2){
            assert(!pea(5)&&shell(5)&&shell(5)->Id()==shellB);
            AShovel(2,6,true);
        }else{
            assert(!shell(6)&&pea(6)&&pea(6)->Id()==peaC&&pea(4)->Id()==peaA&&shell(5)->Id()==shellB);
            std::cerr<<"LAYERQA preserved pea "<<peaA<<" shell "<<shellB<<" unprotected pea "<<peaC<<"\n";
            AvZNext::RequestStop();return;
        }
        ++stage;tick=now;
    });
}
