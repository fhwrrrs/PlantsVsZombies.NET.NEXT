#include <avz.h>
#include <cassert>
#include <iostream>
void AScript(){
    aItemCollector.Stop();
    AConnect([]{return true;},[]{
        auto* main=AGetMainObject();
        if(AGetMainObject()->PlantArray().Count()<5)return;
        long long sums[2]{};
        for(int row=1;row<=main->Rows();++row){
            for(int col=1;col<=9;++col){
                auto p=AGridToCoordinate(row,static_cast<float>(col));int x=-1,y=-1;
                AGridToCoordinate(row,static_cast<float>(col),x,y);
                assert(p.first==x&&p.second==y);
                sums[0]+=x;sums[1]+=y;
                if(col<9){
                    auto next=AGridToCoordinate(row,static_cast<float>(col+1));
                    auto mid=AGridToCoordinate(row,col+.5f);
                    assert(mid.first==std::lround((x+next.first)/2.0)&&mid.second==next.second);
                }
            }
        }
        if(main->Scene()==4){
            auto left=AGridToCoordinate(1,1);auto right=AGridToCoordinate(1,9);
            assert(left.second>right.second);
        }else if(main->Scene()==2){
            assert(AGridToCoordinate(1,1).second==AGridToCoordinate(1,9).second);
        }
        for(auto& p:aAlivePlantFilter){
            if(p.Type()!=APEASHOOTER&&p.Type()!=AFLOWER_POT)continue;
            auto at=AGridToCoordinate(p.Row()+1,static_cast<float>(p.Col()+1));
            assert(at.first==p.Abscissa()+40&&at.second==p.Ordinate()+40);
        }
        for(float column:{0.f,10.f,std::numeric_limits<float>::infinity()}){
            bool refused=false;try{(void)AGridToCoordinate(1,column);}catch(const std::invalid_argument&){refused=true;}assert(refused);
        }
        std::cerr<<"GRIDQA C++ scene "<<main->Scene()<<" count "<<main->Rows()*9<<" sums "<<sums[0]<<" "<<sums[1]<<"\n";
        AvZNext::RequestStop();
    });
}
