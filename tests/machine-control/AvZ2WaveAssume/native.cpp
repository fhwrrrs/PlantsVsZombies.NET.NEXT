#include <avz.h>
#include <cassert>
#include <iostream>
#ifndef QA_NEGATIVE
#define QA_NEGATIVE 0
#endif
void AScript(){
    aItemCollector.Stop();
    if constexpr(QA_NEGATIVE){
        AAssumeWavelength(1,1); // deliberately wrong; no future anchor injected
        assert(AvZNext::Detail::r().anchors.empty());
    }else{
        AConnect(ATime(2,0),[]{
            assert(ANowWave()==2&&ANowTime(2)==0);
            const auto& seen=AvZNext::Detail::r().anchors;
            const int real=seen.at(2)-seen.at(1);
            AAssumeWavelength(1,real);
            assert(seen.at(2)-seen.at(1)==real);
            std::cerr<<"ASSUMEQA already-observed positive gap "<<real<<"\n";
            AvZNext::RequestStop();
        });
    }
}
