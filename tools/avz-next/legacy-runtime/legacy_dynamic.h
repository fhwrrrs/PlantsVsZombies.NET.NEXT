#pragma once
// 200915 independently reviewed dynamic compatibility layer. It requires
// explicitly authorized held native survival and private *read-only* entity
// observations including armour. No mutable or fabricated original pointers.
#include "legacy_runtime.h"
namespace AvZ {
namespace Dynamic {
struct FrameToken {
    long long epoch;int tick;
    static FrameToken Current(){
        auto& r=AvZNext::Detail::r();r.requireFrame();
        return {r.current->epoch,r.current->tick};
    }
    void Check() const{
        if(!AvZNext::Detail::isCurrentObservation(epoch,tick))
            throw std::logic_error("legacy dynamic view cannot be used across native frames");
    }
};
}
class LegacySeed {
    Dynamic::FrameToken frame_;
    ASeed value_;
public:
    LegacySeed(Dynamic::FrameToken frame,const ASeed& value):frame_(frame),value_(value){}
    bool isUsable()const{frame_.Check();return value_.IsUsable();}
    int cd()const{frame_.Check();return value_.Cd();}
};
class LegacySeedArray {
    Dynamic::FrameToken frame_;
    ASeedArray values_;
public:
    LegacySeedArray(Dynamic::FrameToken frame,ASeedArray values):frame_(frame),values_(std::move(values)){}
    LegacySeed operator[](int index)const{frame_.Check();return {frame_,values_[index]};}
    LegacySeed operator+(int index)const{return (*this)[index];}
};
inline LegacySeedArray LegacySeeds(){return {Dynamic::FrameToken::Current(),AGetMainObject()->SeedArray()};}
class LegacyZombie {
    Dynamic::FrameToken frame_;
    AvZNext::PrivateZombieObservation value_;
public:
    LegacyZombie(Dynamic::FrameToken frame,AvZNext::PrivateZombieObservation value):frame_(frame),value_(value){}
    // The private native projection itself includes only actual living native entities.
    bool isExist()const{frame_.Check();return !value_.IsDisappeared();}
    bool isDead()const{frame_.Check();return value_.IsDead();}
    int type()const{frame_.Check();return value_.Type();}
    int hp()const{frame_.Check();return value_.Hp();}
    int oneHp()const{frame_.Check();return value_.OneHp();} // native armour required, no guess
    int row()const{frame_.Check();return value_.Row();}
    float abscissa()const{frame_.Check();return value_.Abscissa();}
};
class LegacyZombieArray {
    Dynamic::FrameToken frame_;
    std::vector<AvZNext::PrivateZombieObservation> values_;
public:
    LegacyZombieArray(Dynamic::FrameToken frame,std::vector<AvZNext::PrivateZombieObservation> values):frame_(frame),values_(std::move(values)){}
    int Count()const{frame_.Check();return static_cast<int>(values_.size());}
    LegacyZombie operator[](int index)const{
        frame_.Check();if(index<0||index>=Count())throw std::out_of_range("legacy native zombie view index");
        return {frame_,values_[static_cast<std::size_t>(index)]};
    }
};
inline LegacyZombieArray LegacyZombies(){return {Dynamic::FrameToken::Current(),AvZNext::PrivateCurrentZombieArray()};}
inline bool LegacyZombieExists(int type){
    auto values=LegacyZombies();
    for(int i=0;i<values.Count();++i){auto z=values[i];if(z.isExist()&&!z.isDead()&&z.type()==type)return true;}
    return false;
}
class LegacyPlantArray {
    Dynamic::FrameToken frame_;
    APlantArray values_;
public:
    LegacyPlantArray(Dynamic::FrameToken frame,APlantArray values):frame_(frame),values_(std::move(values)){}
    // Return current observed native value rather than a pointer.
    APlant operator[](int index)const{frame_.Check();if(index<0||index>=values_.Count())throw std::out_of_range("legacy native plant view index");return values_[index];}
};
inline LegacyPlantArray LegacyPlants(){return {Dynamic::FrameToken::Current(),AGetMainObject()->PlantArray()};}
inline void LegacyPlantIndices(const std::vector<Grid>& cells,int type,std::vector<int>& result){
    result=AGetPlantIndices(cells,type);
}
class LegacyTickRunner {
    ATickRunner runner_;
    bool registered_=false;
public:
    template<class F>void pushFunc(F&& fn){
        Port::registration();
        if(registered_)throw std::logic_error("legacy dynamic runner supports a single reviewed callback");
        registered_=true;runner_.Start(std::forward<F>(fn),ATickRunner::ONLY_FIGHT);
    }
};
inline void CheckLegacyMisses(){
    if(AvZNext::MissedTimes()!=0)throw std::runtime_error("legacy dynamic exact time was missed; stop instead of advancing silently");
}
inline void LegacyDynamicBegin(){
    Port::registration();
    AConnect([]{return true;},[]{CheckLegacyMisses();},ATickRunner::ONLY_FIGHT,-20);
}
}
// On real board departure, check a final missed deadline as well.
AOnExitFight(AvZ::CheckLegacyMisses())
