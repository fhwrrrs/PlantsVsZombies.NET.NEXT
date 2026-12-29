#include <avz.h>
#include <cassert>
#include <cstdlib>
void AScript(){
    AConnect([]{return true;},[]{
        const bool full=std::getenv("QA_FULL_GRID")!=nullptr;
        auto p=AGridToCoordinate(3,2.5f);assert(p.first==200&&p.second==290);
        int known=0,missing=0;
        for(int r=1;r<=6;++r)for(int c=1;c<=9;++c){
            try{
                auto q=AGridToCoordinate(r,float(c));assert(q.first==80*c&&q.second==120+85*(r-1));++known;
            }catch(const std::runtime_error&){++missing;}
        }
        if(full){assert(known==54&&missing==0);auto r=AGridToCoordinate(6,8.5f);assert(r.first==680&&r.second==545);}
        else assert(known==18&&missing==36);
        AvZNext::RequestStop();
    });
}
