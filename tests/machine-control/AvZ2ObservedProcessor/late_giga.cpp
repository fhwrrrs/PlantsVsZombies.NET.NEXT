// Independent native worker: ordinary current observations only.
#include <avz.h>
#include <cassert>
#include <iostream>
void AScript(){
    aItemCollector.Stop();
    AConnect([]{return true;},[]{
        std::array<std::int64_t,6> expected{};
        for(auto& z:aAliveZombieFilter)if(z.Type()==AGIGA_GARGANTUAR)expected.at(z.Row())+=z.Hp();
        std::int64_t peak=0;int row=0;static int positive=0;
        for(int r=1;r<=6;++r){
            auto x=AvZNext::CurrentVisibleGigaHpByRow(r);
            assert(x&&*x==expected.at(r-1));
            if(*x>peak){peak=*x;row=r;}
        }
        auto best=AvZNext::CurrentVisibleGigaPeakRow({1,2,3,4,5,6});
        if(peak>0){
            assert(best==row);++positive;
            std::cerr<<"GIGAQAC "<<ANowTime(ANowWave())<<" peak "<<row<<" hp "<<peak<<'\n';
        }else assert(!best);
        if(positive>=64)AvZNext::RequestStop();
    });
}
