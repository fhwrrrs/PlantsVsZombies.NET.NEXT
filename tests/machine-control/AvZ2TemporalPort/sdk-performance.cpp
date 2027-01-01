#include "temporal_port.h"
#include <iostream>
#include <string>
using namespace AvZNext::Detail;
int main(int argc,char**argv){
 if(argc!=2)return 9;
 try{
   std::string which=argv[1];
   if(which!="no-startup")privateScenarioRound=99;
   if(which=="after-start")r().started=true;
   if(which!="missing")AAsm::SetImprovePerformance(which!="false");
   if(which=="wrong-pair")EnableModsScoped(RemoveFog,AccelerateGame);
   else EnableModsScoped(AccelerateGame,RemoveFog);
   if(which=="duplicate")EnableModsScoped(AccelerateGame,RemoveFog);
   if(which=="late-toggle")AAsm::SetImprovePerformance(false);
   std::cout<<"intent="<<*privateScopedModsIntent<<"\n";
   if(which=="true"&&*privateScopedModsIntent==26)return 0;
   if(which=="false"&&*privateScopedModsIntent==18)return 0;
   return 8;
 }catch(std::exception& e){std::cerr<<e.what()<<"\n";return 3;}
}
