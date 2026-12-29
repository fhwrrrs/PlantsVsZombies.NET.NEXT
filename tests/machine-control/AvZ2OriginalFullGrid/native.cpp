#include <avz.h>
#include <cassert>
#include <cstdlib>
#include <iostream>
void AScript(){
    ASelectCards({APEASHOOTER,ASUNFLOWER,APUFF_SHROOM,ALILY_PAD,AWALL_NUT,APUMPKIN,AICE_SHROOM,AM_ICE_SHROOM,ACOFFEE_BEAN},1);
    AConnect([]{return true;},[]{
        auto* m=AGetMainObject();assert(m->EnemiesHidden()&&m->Rows()==6&&m->Scene()==3);
        assert(AvZNext::OriginalLawnCoordinatesActive());
        const bool full=std::getenv("QA_FULL_GRID")!=nullptr;
        int known=0,unknown=0;
        for(int r=1;r<=m->Rows();++r)for(int c=1;c<=9;++c){
            try{
                const auto q=AGridToCoordinate(r,static_cast<float>(c));
                assert(q.first==80*c&&q.second==120+85*(r-1));
                ++known;
            }catch(const std::runtime_error&){++unknown;}
        }
        if(full){assert(known==54&&unknown==0);const auto f=AGridToCoordinate(6,8.5f);assert(f.first==680&&f.second==545);}
        else assert(known>0&&unknown>0);
        assert(known+unknown==54);
        std::cerr<<"FULLGRIDQA "<<m->GameClock()<<" "<<known<<" "<<unknown<<"\n";
        AvZNext::RequestStop();
    });
}
