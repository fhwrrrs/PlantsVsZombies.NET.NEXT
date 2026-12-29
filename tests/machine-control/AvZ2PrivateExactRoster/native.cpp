#include <dsl/shorthand.h>
#include <cassert>
static int anchor=-1;
#if defined(QA_FLAG)
constexpr int firstWave=9,length=1346;
#else
constexpr int firstWave=1,length=601;
#endif
void AScript(){
    assert(AvZNext::PrivateStartupRound()==0);
    AvZNext::DeclarePrivateScopedMods(2);
    AvZNext::DeclarePrivateExactBase({AZOMBIE,ACONEHEAD_ZOMBIE,ABUCKETHEAD_ZOMBIE,AZOMBIE,ABUNGEE_ZOMBIE}
#if defined(QA_HISTORIC_FLAG)
        ,true
#endif
    );
    AvZNext::DeclarePrivateExactWave(2,{ABUCKETHEAD_ZOMBIE,AZOMBIE});
#if defined(QA_FLAG_OVERRIDE)
    AvZNext::DeclarePrivateExactWave(10,{AZOMBIE,ABUCKETHEAD_ZOMBIE});
#endif
    ASetWavelength(firstWave,length);
    ASelectCards({APEASHOOTER,ASUNFLOWER,APUFF_SHROOM,ALILY_PAD,AWALL_NUT,APUMPKIN,AICE_SHROOM,AM_ICE_SHROOM,ACOFFEE_BEAN},1);
    auto verify=[](int wave){
        auto p=AGetMainObject()->ZombieList();const std::vector<int> base{AZOMBIE,ACONEHEAD_ZOMBIE,ABUCKETHEAD_ZOMBIE,AZOMBIE};const std::vector<int> override2{ABUCKETHEAD_ZOMBIE,AZOMBIE};
        for(int w=1;w<=20;++w)for(int j=0;j<50;++j){
            int expected=w==2?override2[j%override2.size()]:base[((w-1)*50+j)%base.size()];
#if defined(QA_FLAG_OVERRIDE)
            if(w==10)expected=(j%2==0?AZOMBIE:ABUCKETHEAD_ZOMBIE);
            if(w==20&&j>=1&&j<=4)expected=ABUNGEE_ZOMBIE;
#if defined(QA_HISTORIC_FLAG)
            if(w==10&&j>=1&&j<=4)expected=ABUNGEE_ZOMBIE;
#endif
#else
            if((w==10||w==20)&&j>=1&&j<=4)expected=ABUNGEE_ZOMBIE;
#endif
            if(j==0&&(w==10||w==20))expected=AFLAG_ZOMBIE;
            assert(p[(w-1)*50+j]==static_cast<std::uint32_t>(expected));
        }
        auto native=AvZNext::PrivateNewWaveZombies();std::vector<int> actual,expected;
        std::sort(native.begin(),native.end(),[](const auto& a,const auto& b){return a.Id()<b.Id();});
        for(const auto& z:native)actual.push_back(z.Type());
        for(int i=0;i<50;i++)expected.push_back(static_cast<int>(p[(wave-1)*50+i]));
        assert(actual==expected&&actual.size()==50); // chronological native identities, not just histogram
        std::cerr<<"EXACTQA wave="<<wave<<" actual="<<actual.size()<<" bungees="<<std::count(actual.begin(),actual.end(),ABUNGEE_ZOMBIE)<<" tick="<<AGetMainObject()->GameClock()<<'\n';
    };
    OnWave(firstWave) [verify]{anchor=AGetMainObject()->GameClock();verify(firstWave);};
    OnWave(firstWave+1) [verify]{assert(AGetMainObject()->GameClock()-anchor==length);verify(firstWave+1);AvZNext::RequestStop();};
}
