
#include "avz.h"
#include <cstdlib>
#include <string>
namespace {AIceFiller a,b;APlantFixer fixer;}
void AScript(){
    const char* env=std::getenv("R57_CASE");const std::string mode=env?env:"";
    AConnect(ATime(1,0),[mode]{
        if(mode=="dual"||mode=="low"||mode=="no-price"){
            a.Start({{1,1}});a.SetTempPositions({{5,1}});a.SetIceSeedList({AICE_SHROOM,AM_ICE_SHROOM});
        }else if(mode=="reject"){
            ACard(AICE_SHROOM,3,1);a.Start({{1,1}});a.SetIceSeedList({AICE_SHROOM});
        }else if(mode=="compete"){
            a.Start({{1,1}});a.SetIceSeedList({AICE_SHROOM});b.Start({{2,1}});b.SetIceSeedList({AICE_SHROOM});
        }else if(mode=="missing"){
            fixer.Start(AWALL_NUT,{{1,1},{1,2},{1,3},{1,4}},150);
        }else if(mode=="lowest"){
            fixer.Start(AWALL_NUT,{{1,1},{1,2},{1,3}},150);
        }else if(mode=="equal"){
            fixer.Start(AWALL_NUT,{{1,3}},150);
        }else if(mode=="coffee-low"){
            fixer.Start(ASCAREDY_SHROOM,{{1,1}},150);fixer.SetIsUseCoffee(true);
        }else if(mode=="coffee-live"||mode=="coffee-conflict-accept"||mode=="coffee-conflict-reject"){
            fixer.Start(APUFF_SHROOM,{{1,1}},150);fixer.SetIsUseCoffee(true);
        }else if(mode=="coffee-explicit"){
            a.Start({{1,1}});a.Coffee(1,2);
        }else if(mode=="coffee-after-ack"){
            a.Start({{1,1}});a.SetIceSeedList({AICE_SHROOM});
        }else throw std::invalid_argument("expected R57_CASE");
    });
    if(mode=="coffee-conflict-accept"||mode=="coffee-conflict-reject")AConnect(ATime(1,1),[]{ACard(ACOFFEE_BEAN,1,2);});
    if(mode=="coffee-after-ack")AConnect(ATime(1,1),[]{a.Coffee();});
    AConnect([]{return AGetMainObject()->GameClock()>=105;},[mode]{
        if(mode=="coffee-conflict-accept"||mode=="coffee-conflict-reject"){
            if(fixer.Status().completed!=1)throw std::runtime_error("coffee fix did not complete once");
        }
        a.Stop();b.Stop();fixer.Stop();AvZNext::RequestStop();
    },ATickRunner::ONLY_FIGHT,20);
}
