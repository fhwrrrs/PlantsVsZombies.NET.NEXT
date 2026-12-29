#include <avz.h>
#include <cassert>
int main(){
    auto& r=AvZNext::Detail::r();
    AZombie local(11,AZOMBIE,0,640.f,270);
    bool unobserved=false;try{(void)local.IsExist();}catch(const std::logic_error&){unobserved=true;}
    assert(unobserved);
    auto captured=local.WithCapturedAlive(1,10);
    r.current.emplace();r.current->epoch=1;r.current->tick=10;r.runningCallback=true;
    assert(captured.IsExist()&&!captured.IsDead()&&!captured.IsDisappeared());
    r.current->tick=11;bool stale=false;try{(void)captured.IsExist();}catch(const std::logic_error&){stale=true;}assert(stale);
    r.runningCallback=false;r.current.reset();
#ifdef PVZ_NEXT_VERIFY_DSL_TRIG
    AAssumeWavelength({{1,601},{3,1000}});
    assert(r.connections.size()==2&&r.anchors.empty()&&r.connections.front()->time->wave==2);
    bool dup=false;try{AAssumeWavelength({{4,601},{4,602}});}catch(const std::invalid_argument&){dup=true;}
    assert(dup&&r.connections.size()==2&&r.anchors.empty());
    r.anchors[1]=1000;r.anchors[2]=1601;
    r.connections.front()->invoke();
    AAssumeWavelength(1,601);assert(r.connections.size()==2);
    bool mismatch=false;try{AAssumeWavelength(1,602);}catch(const std::runtime_error&){mismatch=true;}
    assert(mismatch&&r.anchors.at(2)==1601);
#else
    bool disabled=false;try{AAssumeWavelength(1,601);}catch(const std::logic_error&){disabled=true;}
    assert(disabled&&r.connections.empty()&&r.anchors.empty());
#endif
}
