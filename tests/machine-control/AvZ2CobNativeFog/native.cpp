#include <avz.h>
#include <cassert>
void AScript(){
 static long long request=0;static int began=-1, hidden=0, checks=0;
 AConnect([]{return true;},[]{
  const auto tick=AGetMainObject()->GameClock();
  int visible=0,unknown=0;int sr=0,sc=0,hc=0;
  bool ready=false;
  for(const auto& p:aAlivePlantFilter)if(p.Type()==ACOB_CANNON){
   if(p.ObservedCobReady().has_value()){
    ++visible;sr=p.Row()+1;sc=p.Col()+1;ready=*p.ObservedCobReady();
    assert(p.ObservedCobState().has_value());
   }else{
    ++unknown;hc=p.Col()+1;assert(!p.ObservedCobState()&&!p.ObservedCobCooldown());
   }
  }
  if(!visible&&!unknown&&tick<=3)return;
  assert(visible==1&&unknown==1);
  ++checks;
  if(!request&&ready){
   hidden=hc;bool refused=false;
   try{ACobManager::RawFire(sr,hc,1,2.5f);}catch(const std::logic_error&){refused=true;}
   assert(refused&&AvZNext::Pending()==0);
   began=tick;ACobManager::RawFire(sr,sc,1,2.5f);request=AvZNext::LastRequestId();
   std::cerr<<"FOGQA public visible source "<<sr<<","<<sc<<" hidden source "<<sr<<","<<hidden<<" refused locally before native request "<<tick<<'\n';
  }
  if(request&&AvZNext::Ack(request)){
   auto* a=AvZNext::Ack(request);assert(a->result=="fired"&&a->observedTick==began);
   if(tick>began+420){assert(checks>900);AvZNext::RequestStop();}
  }
 });
}
