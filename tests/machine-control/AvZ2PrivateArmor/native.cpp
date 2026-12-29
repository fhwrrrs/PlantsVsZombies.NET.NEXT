#include <avz.h>
#include <cassert>
void AScript(){
    AConnect([]{return true;},[]{
        const std::map<int,std::pair<int,int>> expected{{AZOMBIE,{0,0}},{ACONEHEAD_ZOMBIE,{370,0}},{ABUCKETHEAD_ZOMBIE,{1100,0}},{ASCREEN_DOOR_ZOMBIE,{0,977}},{AFOOTBALL_ZOMBIE,{1277,0}},{AGARGANTUAR,{0,0}}};
        auto observed=AvZNext::PrivateCurrentZombieArray();if(observed.size()<expected.size())return;
        assert(observed.size()==expected.size());
        for(const auto& z:observed){auto it=expected.find(z.Type());assert(it!=expected.end());assert(z.Abscissa()>1000&&z.OneHp()==it->second.first&&z.TwoHp()==it->second.second);std::cerr<<"ARMORQA "<<z.Type()<<' '<<z.Id()<<' '<<z.OneHp()<<' '<<z.TwoHp()<<'\n';}
        assert(AAliveFilter<AZombie>().begin()==AAliveFilter<AZombie>().end());
        AvZNext::RequestStop();
    });
}
