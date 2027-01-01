#include "avz.h"
#include <set>
#include <stdexcept>
void AScript(){
    aItemCollector.Stop();
    AConnect([]{return true;},[]{
        static std::set<int> ids; static bool armed=false;
        const std::set<int> want{1,2,3,4,5,6,17,23};
        std::set<int> types,now;
        for(auto& d:aAliveItemFilter){
            if(!want.count(d.Type())||d.IsCollected()||d.IsDisappeared()||!std::isfinite(d.Abscissa())||!std::isfinite(d.Ordinate()))throw std::logic_error("invalid observed item");
            types.insert(d.Type());now.insert(d.Id());
        }
        if(!armed&&types==want){
            if(now.size()!=8)throw std::logic_error("hidden/special drop leaked");
            if(AAliveFilter<AItem>([](AItem *i){return i->Type()==23;}).Size()!=1)throw std::logic_error("chocolate filter");
            ids=now;armed=true;aItemCollector.SetInterval(5);aItemCollector.SetTypeList({1,2,3,4,5,6,17,23});aItemCollector.Start();
        }else if(armed){
            bool any=false;for(auto id:ids)any|=now.count(id)!=0;
            if(!any&&AvZNext::Pending()==0)AvZNext::RequestStop();
        }
    });
}
