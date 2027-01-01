#pragma once
// Scoped clean-room compatibility: the pinned Temporal strategy calls this only
// for AZOMBONI. It is a model of the original predictor, not a simulation
// claim about NEXT's actual future. No process-memory or plugin pointer access.
#include "avz.h"
#include <cmath>
namespace _qrmd {
inline std::vector<float> AGetZombieAbscissas(AvZNext::PrivateZombieObservation::ForecastKey key,int ticks){
    const auto& f=AvZNext::PrivateEntityFrame();
    if(!AvZNext::OriginalLawnCoordinatesActive()||f.main.Scene()!=3||f.main.Rows()!=6)
        throw std::logic_error("strict forecast requires actual original-coordinate fog-pool view");
    if(key.epoch!=f.epoch||key.tick!=f.tick)throw std::logic_error("stale forecast key");
    if(ticks<0||ticks>820)throw std::invalid_argument("unsupported forecast interval");
    const AvZNext::PrivateZombieObservation* current=nullptr;
    for(const auto& z:f.privateZombies)if(z.id==key.identity){if(current)throw std::logic_error("ambiguous forecast identity");current=&z;}
    if(!current||current->Type()!=AZOMBONI)throw std::logic_error("forecast subset requires one current Zomboni");
    if(current->originalXOffset!=*f.originalLawnOffset)throw std::logic_error("forecast coordinate origin mismatch");
    float x=current->Abscissa();
    if(!std::isfinite(x)||x < -4096.f||x > 4096.f)throw std::domain_error("invalid observed forecast coordinate");
    std::vector<float> out;out.reserve(static_cast<std::size_t>(ticks)+1);out.push_back(x);
    for(int elapsed=0;elapsed<ticks;++elapsed){
        // AvZLib uses the integer part for the speed band and rounds movement
        // to binary32 BEFORE subtracting. Algebraically rearranged formulae
        // can round differently at an integer-cell boundary.
        const int pos=static_cast<int>(x);
        const float step=pos<400?0.1f:pos>=700?0.25f:static_cast<float>(0.25-0.0005*(700-pos));
        x-=step;out.push_back(x);
    }
    return out;
}
}
using _qrmd::AGetZombieAbscissas;
