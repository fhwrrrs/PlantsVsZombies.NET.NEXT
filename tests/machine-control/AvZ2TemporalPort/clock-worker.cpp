#include "avz.h"
#include <iostream>
#include <string>
int main(){
 try {
   long long ep;int tick0;struct PlantRequest{int type,row,col,id;long long rid;};std::array<PlantRequest,2> req;
   std::string tag;if(!(std::cin>>tag>>ep>>tick0)||tag!="BOOT")return 2;
   for(auto& q:req){if(!(std::cin>>q.type>>q.row>>q.col>>q.id>>q.rid))return 2;}
   std::string tail;std::getline(std::cin,tail);
   auto& r=AvZNext::Detail::r();r.plantEffectsEnabled=true;
   r.firstActiveScript=[&]{
      if(r.current->tick!=tick0)throw std::logic_error("must observe call on planting tick");
      r.issued=2;r.serial=2;
      for(const auto& q:req){
         r.pending.insert(q.rid); r.recordEffectCard(q.type,q.row,q.col,q.rid);
         auto p=AGetPlantPtr(q.row,q.col,q.type);
         if(!p||p->Id()!=q.id)throw std::logic_error("new held owner not observed");
         ASetPlantActiveTime(static_cast<APlantType>(q.type),100);
      }
   };
   int prev=tick0-1;
   for(;;){
     std::string line;if(!std::getline(std::cin,line))return 2;
     if(line=="FINISH"){if(!r.effectVerifications.empty())return 4;std::cout<<"FINISHED "<<prev<<"\n"<<std::flush;return 0;}
     std::istringstream in(line);AvZNext::Detail::Frame f;int np,ne,na;std::string extra;
     if(!(in>>tag>>f.tick>>np>>ne>>na)||in>>extra||tag!="FRAME"||f.tick!=prev+1||np<0||np>256||ne<0||ne>16||na<0||na>2)return 2;
     prev=f.tick;f.epoch=ep;f.wave=0;f.main=AMainObject(0,prev,3,6,false);f.plantEffectsAvailable=true;f.originalFullPlantView=true;f.originalPlantLookup=true;
     for(int i=0;i<np;++i){
        int id,ty,row,col,hp,sl;if(!(std::cin>>tag>>id>>ty>>row>>col>>hp>>sl)||tag!="P")return 2;
        f.originalFullPlants.emplace_back(id,ty,row-1,col-1,hp,sl!=0);f.plants.emplace_back(id,ty,row-1,col-1,hp,sl!=0);std::getline(std::cin,tail);
     }
     for(int i=0;i<ne;++i){AvZNext::ObservedPlantEffect e;
       if(!(std::cin>>tag>>e.sequence>>e.identity>>e.type>>e.row>>e.col>>e.tick)||tag!="E")return 2;f.plantEffects.push_back(e);std::getline(std::cin,tail);}
     for(int i=0;i<na;++i){AvZNext::Receipt a;
       if(!(std::cin>>tag>>a.id>>a.result>>a.observedTick)||tag!="A")return 2;f.acks.push_back(a);std::getline(std::cin,tail);}
     r.observe(std::move(f),std::cout);std::cout<<"FRAME_DONE "<<prev<<" "<<r.effectVerifications.size()<<"\n"<<std::flush;
   }
 }catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 3;}
}
