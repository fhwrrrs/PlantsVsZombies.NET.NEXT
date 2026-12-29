#include <avz.h>
#include <cassert>
int main(){
 auto& r=AvZNext::Detail::r();r.runningCallback=true;r.current.emplace();
 auto& f=*r.current;f.epoch=7;f.tick=10;f.main=AMainObject(500,10,0,5,false);
 f.plants.emplace_back(11,APEASHOOTER,0,0,300,false);
 f.plants.emplace_back(12,ASUNFLOWER,0,1,300,false);
 f.plants.emplace_back(13,ASUNFLOWER,1,0,300,false);
 int count=0;for(auto& p:aAlivePlantFilter){assert(p.Hp()>0);assert(aAlivePlantFilter.Size()==3);for(auto& q:aAlivePlantFilter){assert(q.Hp()>0);}++count;}
 assert(count==3);
}
