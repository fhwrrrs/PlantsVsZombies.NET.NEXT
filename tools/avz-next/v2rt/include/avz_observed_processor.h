#pragma once
namespace AvZNext {
// An ordinary current-frame geometric overlap, not a future attack prediction.
// Returned by identity, with optional unknown; no escaped native/borrowed pointer.
struct ObservedCollision {
    bool sameRow;
    int signedHorizontalOverlap;
    int nativeMinimumOverlap;
    bool HorizontalCriterionMet()const{return sameRow&&signedHorizontalOverlap>=nativeMinimumOverlap;}
};
inline std::optional<ObservedCollision> CurrentAttackOverlap(int zombieIdentity,int plantIdentity){
    auto& r=Detail::r();r.requireFrame();
    if(r.current->main.EnemiesHidden())return std::nullopt;
    const AZombie* z=nullptr;const APlant* p=nullptr;
    for(const auto& candidate:r.current->zombies)if(candidate.Id()==zombieIdentity)z=&candidate;
    for(const auto& candidate:r.current->plants)if(candidate.Id()==plantIdentity)p=&candidate;
    if(!z||!p||!z->HasHorizontalGeometry())return std::nullopt;
    auto defense=p->ObservedHorizontalDefense();if(!defense)return std::nullopt;
    const int za=z->EffectiveAttackLeft(),zr=za+z->EffectiveAttackWidth();
    const int pa=defense->effectiveDefenseLeft,pr=pa+defense->effectiveDefenseWidth;
    // Match stock horizontal rectangle signed overlap. Native targetability,
    // phase, plant layer etc. are additional conditions, not inferred here.
    return ObservedCollision{z->Row()==p->Row(),std::min(zr,pr)-std::max(za,pa),z->Type()==ADIGGER_ZOMBIE?5:20};
}
inline std::optional<std::int64_t> CurrentVisibleGigaHpByRow(int row){
    auto& r=Detail::r();r.requireFrame();
    if(row<1||row>r.current->main.Rows()||r.current->main.EnemiesHidden())return std::nullopt;
    std::int64_t sum=0;
    for(const auto& z:r.current->zombies)if(z.Row()+1==row&&z.Type()==AGIGA_GARGANTUAR)sum+=z.Hp();
    return sum; // only currently visible, never future/enemies behind fog
}
inline std::optional<int> CurrentVisibleGigaPeakRow(const std::vector<int>& rows){
    int best=-1;std::int64_t hp=0;
    for(int row:rows){auto value=CurrentVisibleGigaHpByRow(row);if(!value)return std::nullopt;
        if(*value>hp){hp=*value;best=row;}}
    return best<0?std::nullopt:std::optional<int>(best);
}
// Same-time observed body animation only; no inferred remaining windup,
// predicted collision, attack result, or original process memory offset.
inline std::optional<float> CurrentVisibleGiantHammerRate(int zombieIdentity){
    auto& r=Detail::r();r.requireFrame();
    if(r.current->main.EnemiesHidden())return std::nullopt;
    for(const auto& z:r.current->zombies){
        if(z.Id()!=zombieIdentity)continue;
        if(z.Type()!=AGARGANTUAR&&z.Type()!=AGIGA_GARGANTUAR)return std::nullopt;
        try{
            if(!z.IsHammering())return std::nullopt;
            return z.AnimationPtr()->CirculationRate();
        }catch(const std::runtime_error&){return std::nullopt;}
    }
    return std::nullopt;
}
enum class PublicLevelProfile {Slow,Variable,White,Fast,TopSpeed};
inline std::optional<PublicLevelProfile> ClassifyPublicRoster(std::optional<bool> giga,std::optional<bool> garg,
    std::optional<bool> zamboni,std::optional<bool> football,std::optional<bool> bucket){
    std::array<std::optional<bool>,5> evidence{giga,garg,zamboni,football,bucket};
    std::optional<PublicLevelProfile> consensus;
    // Enumerate unknowns only as epistemic possibilities, never as actual
    // enemies or future waves. A result requires every consistent possibility
    // to be the same profile, not a guessed negative.
    for(unsigned mask=0;mask<32;++mask){
        bool consistent=true;for(unsigned i=0;i<evidence.size();++i)
            if(evidence[i]&&*evidence[i]!=static_cast<bool>(mask&(1u<<i))){consistent=false;break;}
        if(!consistent)continue;
        const bool g=mask&1,G=mask&2,Z=mask&4,F=mask&8,B=mask&16;
        PublicLevelProfile result;
        if(g) result=G||(Z&&(F||B))?PublicLevelProfile::Slow:PublicLevelProfile::Variable;
        else if(G) result=(Z||F||B)?PublicLevelProfile::Slow:PublicLevelProfile::White;
        else if(F||B)result=Z?PublicLevelProfile::Fast:PublicLevelProfile::White;
        else result=PublicLevelProfile::TopSpeed;
        if(consensus&&*consensus!=result)return std::nullopt;
        consensus=result;
    }
    return consensus;
}
inline std::optional<PublicLevelProfile> ClassifyPublicPreview(){
    return ClassifyPublicRoster(PreviewZombieType(AGIGA_GARGANTUAR),PreviewZombieType(AGARGANTUAR),
        PreviewZombieType(AZOMBONI),PreviewZombieType(AFOOTBALL_ZOMBIE),PreviewZombieType(ABUCKETHEAD_ZOMBIE));
}
}
