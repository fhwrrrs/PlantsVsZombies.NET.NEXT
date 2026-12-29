#include <avz.h>
#include <cassert>
#include <cstdint>
void AScript(){
    AConnect([]{return true;},[count=0,prior=-1,planHash=std::uint64_t{}]()mutable{
        auto* m=AGetMainObject();
        const int refresh=m->RefreshCountdown();
        auto values=m->ZombieList();
        assert(values.size()>=50&&values.size()<=5000&&values.size()%50==0);
        std::uint64_t hash=14695981039346656037ULL;
        int valid=0;
        for(std::size_t i=0;i<values.size();i++){
            const auto x=values[i];
            assert(x<=32||x==UINT32_MAX);
            hash=(hash^x)*1099511628211ULL;
            if(x!=UINT32_MAX)valid++;
        }
        assert(valid>0);
        try{(void)values[values.size()];assert(false);}catch(const std::out_of_range&){}
        if(count>0)assert(hash==planHash&&refresh==prior-1);
        planHash=hash;prior=refresh;++count;
        std::cerr<<"PRIVATEPROOF "<<m->GameClock()<<' '<<refresh<<' '<<hash<<' '<<valid<<' '<<values.size()<<'\n';
        if(count==25)AvZNext::RequestStop();
    });
}
