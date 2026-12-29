#include <dsl/shorthand.h>
#include <cassert>

// Independently authored natural-wave adaptation. No prescribed roster,
// invented wavelength, forced mushroom time, or future information. When a
// desired action is unavailable, keep waiting on current public state and
// record the miss on next natural anchor. This deliberately is not the
// original scripted timing contract.
void AScript(){
    ASelectCards("IINAW LPccc",1);
    aPlantFixer.Start(APUMPKIN,{},4000/3);
    struct Plan {int wave=0,anchor=0;bool mushroom=false,cannons=false,cherry=false;};
    auto plan=std::make_shared<Plan>();
    auto ready=[](int type){auto* s=AGetSeedPtr(type);return s&&s->CanPickUp();};
    auto place=[ready](int type,const std::vector<AGrid>& cells){
        if(!ready(type))return false;
        int base=type>=AM_PEASHOOTER?type-AM_PEASHOOTER:type;
        for(auto g:cells)if(AvZNext::Detail::maintenanceVisibleLegal(base,g)){
            ACard(static_cast<APlantType>(type),g.row,g.col);
            std::cerr<<"C4QA ordinary plant request "<<type<<' '<<g.row<<' '<<g.col<<' '<<AvZNext::LastRequestId()<<'\n';return true;
        }
        return false;
    };
    AConnect([]{return true;},[plan,place]{
        auto& p=*plan;int w=ANowWave(false);int t=AGetMainObject()->GameClock();
        if(w<1||w>20)return;
        if(w!=p.wave){
            if(p.wave)std::cerr<<"C4QA close prior wave "<<p.wave<<" mushroom="<<p.mushroom<<" cannons="<<p.cannons<<" cherry="<<p.cherry<<'\n';
            p=Plan{w,t,false,false,false};
            std::cerr<<"C4QA observed anchor "<<w<<' '<<t<<'\n';
        }
        int age=t-p.anchor;
        if(!p.mushroom&&age>=100){
            if(w%4==1||w%4==2||w==20)
                p.mushroom=place(AICE_SHROOM,{{3,5}})||place(AM_ICE_SHROOM,{{3,5}});
            else if(w%4==3)
                p.mushroom=place(ADOOM_SHROOM,{{3,8},{3,9},{4,9}});
        }
        int delay=w%4==0?175:1165;
        if(!p.cannons&&w%4!=3&&age>=delay&&aCobManager.GetUsableList().size()>=2){
            int a=aCobManager.Fire(2,8.75f),b=aCobManager.Fire(5,8.75f);
            std::cerr<<"C4QA ordinary fire result "<<w<<' '<<a<<' '<<b<<'\n';
            p.cannons=a>=0&&b>=0;
        }
        if(w==10&&!p.cherry&&age>=300)p.cherry=place(ACHERRY_BOMB,{{2,9}});
    });
}
