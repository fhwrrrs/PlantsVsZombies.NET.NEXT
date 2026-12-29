// Independent component-driven FE high-round QA. No source strategy imported.
// Only explicit private held observation and ordinary seed/placement requests.
#include <avz.h>
#include <array>
#include <cassert>
#include <cmath>
#include <iostream>
#include <limits>
#include <map>
#include <vector>
namespace {
using Zombie=AvZNext::PrivateZombieObservation;
constexpr std::array<AGrid,16> shells={{{1,1},{1,2},{1,3},{2,1},{3,5},{3,6},{4,5},{4,6},{5,1},{6,1},{6,2},{6,3},{1,4},{2,4},{5,4},{6,4}}};
constexpr std::array<AGrid,8> fumes={{{1,4},{2,4},{5,4},{6,4},{1,5},{2,5},{5,5},{6,5}}};
constexpr std::array<AGrid,12> land={{{1,6},{2,6},{5,6},{6,6},{1,7},{2,7},{5,7},{6,7},{1,8},{2,8},{5,8},{6,8}}};
constexpr std::array<AGrid,8> water={{{3,5},{4,5},{3,6},{4,6},{3,7},{4,7},{3,8},{4,8}}};
std::map<std::pair<int,int>,int> backoff;
std::vector<Zombie> zombies;
int now=0,last=-1,lastFreeze=-10000;
long long pending=0;
APlantType sent=APEASHOOTER; AGrid sentCell{0,0};std::string purpose;
int requests=0,success=0,refused=0,unsafe=0,unknownProjection=0;
bool entered=false;
struct Lifecycle:AStateHook {
 void _EnterFight()override{entered=true;if(AGetMainObject()->Scene()!=3||!AvZNext::Hidden())throw std::runtime_error("expected actual fog");}
 void _ExitFight()override{std::cerr<<"FULL EXIT "<<AvZNext::ObservedFightExitReason()<<" requests "<<requests<<" successful "<<success<<" rejected "<<refused<<" unsafe "<<unsafe<<" unsupportedProjection "<<unknownProjection<<'\n';}
} lifecycle;
int cell(AGrid g){return (g.row-1)*9+g.col-1;}
int lawnX(AGrid g){
 // Original FE's immutable 80px horizontal lattice, anchored in the
 // current SDK-validated native original coordinate mode. No claim of
 // visibility/legality for concealed columns; native ACK remains final.
 if(!AvZNext::OriginalLawnCoordinatesActive()||g.row<1||g.row>6||g.col<1||g.col>9||
    AGridToCoordinate(1,1.f).first!=80||AGridToCoordinate(1,2.f).first!=160)
    throw std::logic_error("actual current original FE lattice unavailable");
 return 80*g.col;
}
bool has(AGrid g,int type){return AGetPlantPtr(g.row,g.col,type)!=nullptr;}
bool freeTop(AGrid g){
 for(auto& p:aAlivePlantFilter)if(p.Row()==g.row-1&&p.Col()==g.col-1&&p.Type()!=ALILY_PAD&&p.Type()!=APUMPKIN)return false;
 return true;
}
bool ready(APlantType s,AGrid g){
 if(!AIsSeedUsable(s)||backoff[{s,cell(g)}]>now)return false;
 auto seed=AGetCardPtr(s);if(!seed||!seed->HasCooldownFields()||!seed->IsUsable())return false;
 auto cost=seed->ObservedCost();if(!cost||AGetMainObject()->Sun()<*cost)return false;
 if(auto cd=AvZNext::PublicGridCooldown(g);cd&&cd->Remaining()>0)return false;
 int base=static_cast<int>(s);if(base>=AM_PEASHOOTER)base-=AM_PEASHOOTER;
 auto reject=AAsm::GetPlantRejectType(base,g.row-1,g.col-1);
 return reject==AAsm::NIL||reject==AAsm::UNAVAILABLE;
}
bool danger(AGrid g,int horizon,bool expendable){
 auto x=lawnX(g);
 for(const auto& z:zombies){
  if(!z.HasDetails())throw std::logic_error("native private detail unavailable");
  const float dx=std::abs(z.Abscissa()-static_cast<float>(x));
  int dr=std::abs(z.Row()-(g.row-1));
  if(z.Type()==AJACK_IN_THE_BOX_ZOMBIE&&dr<=1&&dx<=150&&z.State()==16&&z.StateCountdown()<=horizon){++unsafe;return true;}
  if(dr==0&&z.Type()==AZOMBONI&&dx<=220){
   try{
    auto path=AvZNext::EstimatePrivateGroundMotion(z.Id(),horizon);
    if(std::any_of(path.begin(),path.end(),[&](float pos){return pos+10<=x+50&&pos+143>=x+30;})){++unsafe;return true;}
   }catch(const std::domain_error&){++unknownProjection;++unsafe;return true;}
  }
  if(!expendable&&dr==0&&(z.Type()==AGARGANTUAR||z.Type()==AGIGA_GARGANTUAR)&&dx<100&&z.State()==70){++unsafe;return true;}
 }
 return false;
}
bool send(APlantType seed,AGrid g,std::string why,int horizon=0,bool expendable=false){
 if(!ready(seed,g)||(horizon&&danger(g,horizon,expendable)))return false;
 assert(!pending&&AvZNext::Pending()==0);
 ACard(seed,g.row,g.col);pending=AvZNext::LastRequestId();sent=seed;sentCell=g;purpose=std::move(why);++requests;
 std::cerr<<"FULL REQ "<<pending<<" tick "<<now<<" wave "<<ANowWave()<<" seed "<<seed<<" row "<<g.row<<" col "<<g.col<<" "<<purpose<<" sun "<<AGetMainObject()->Sun()<<'\n';return true;
}
bool freeLand(APlantType seed,int horizon,std::string why){
 for(auto c:land)if(freeTop(c)&&send(seed,c,why,horizon))return true;
 return false;
}
double weight(const Zombie& z){
 double h=z.Hp()+z.OneHp()+z.TwoHp(); return (z.Type()==AGIGA_GARGANTUAR||z.Type()==AGARGANTUAR)?std::max(2.,h/1000.):std::max(.3,h/500.);
}
bool actions(){
 // Preserve permanent defenses; explicitly exclude all four laddered pumpkins.
 for(auto c:shells){if(freeTop(c))continue;auto p=AGetPlantPtr(c.row,c.col,APUMPKIN);if((!p||p->Hp()<1900)&&send(APUMPKIN,c,"repair-shell",100))return true;}
 // Evaluate native combat only; no future roster/table knowledge.
 std::array<double,6> lane{};
 int close=0,balloons=0,heavy=0;double load=0;
 for(const auto& z:zombies){if(z.Abscissa()>790)continue;if(z.Type()==ABALLOON_ZOMBIE)++balloons; if(z.Abscissa()<650){++close;load+=weight(z); if(z.Type()==AGIGA_GARGANTUAR||z.Type()==AGARGANTUAR)++heavy; lane[static_cast<size_t>(z.Row())]+=weight(z)*(z.Abscissa()<420?2:1);}}
 if(balloons&&freeLand(ABLOVER,100,"clear-balloon"))return true;
 // Actual cooldown naturally limits ice; demand observed pressure and stagger.
 if(close>=10&&heavy>=2&&now-lastFreeze>=550&&freeLand(AICE_SHROOM,100,"crowd-freeze"))return true;
 if(load>=12){
  int row=static_cast<int>(std::max_element(lane.begin(),lane.end())-lane.begin())+1;
  if(lane[static_cast<size_t>(row-1)]>=4&&(row<3||row>4)){
    for(int col:{8,7,6})if(freeTop({row,col})&&send(AJALAPENO,{row,col},"lane-ash",100))return true;
  }
 }
 // Choose ash near actual local mass but never consume water core/lawn core plants.
 if(load>=11&&close>=8){
  struct Candidate{AGrid g;double score;};std::vector<Candidate> choices;
  auto score=[&](AGrid g){double v=0;float x=static_cast<float>(lawnX(g));
    for(const auto& z:zombies){if(std::abs(z.Row()-(g.row-1))<=1&&std::abs(z.Abscissa()-x)<180)v+=weight(z);}return v;};
  for(auto c:land)if(freeTop(c))choices.push_back({c,score(c)});
  for(auto c:water)if(c.col>=7&&freeTop(c))choices.push_back({c,score(c)});
  std::ranges::sort(choices,[](auto a,auto b){return a.score>b.score;});
  for(auto [c,v]:choices){if(v<5)break;
   bool wet=c.row==3||c.row==4;
   if(wet&&!has(c,ALILY_PAD)){
     if((AIsSeedUsable(ADOOM_SHROOM)||AIsSeedUsable(AM_DOOM_SHROOM))&&send(ALILY_PAD,c,"ash-support",100))return true;
     continue;
   }
   if(send(ADOOM_SHROOM,c,"mass-doom",100)||send(AM_DOOM_SHROOM,c,"mass-copy-doom",420))return true;
   if(!wet&&send(ACHERRY_BOMB,c,"mass-cherry",100))return true;
  }
 }
 // Repair lost fume rows legally.
 for(auto c:fumes)if(freeTop(c)&&send(AFUME_SHROOM,c,"repair-fume",100))return true;
 // Place expendable fodder only on currently threatened land lanes, ahead of core.
 for(auto c:land){
    if(!freeTop(c))continue;
    auto x=static_cast<float>(lawnX(c));
    bool target=std::any_of(zombies.begin(),zombies.end(),[&](const auto& z){return z.Row()==c.row-1&&(z.Type()==AGARGANTUAR||z.Type()==AGIGA_GARGANTUAR)&&z.Abscissa()>x-40&&z.Abscissa()<x+130;});
    if(target&&(send(APUFF_SHROOM,c,"fodder",50,true)||send(ASQUASH,c,"giant-squash",80,true)))return true;
 }
 return false;
}
void step(){
 if(!entered||!AvZNext::OriginalLawnCoordinatesActive()||AGetMainObject()->Scene()!=3)throw std::logic_error("full isolated observation profile absent");
 now=AGetMainObject()->GameClock();auto wave=ANowWave();
 if(wave!=last){std::cerr<<"FULL WAVE "<<wave<<" tick "<<now<<" sun "<<AGetMainObject()->Sun()<<" requests "<<requests<<" success "<<success<<" refusals "<<refused<<'\n';last=wave;}
 if(pending){auto a=AvZNext::Ack(pending);if(!a)return;
  if(a->result=="planted"){++success;if(sent==AICE_SHROOM)lastFreeze=now;}
  else{++refused;backoff[{sent,cell(sentCell)}]=now+150;}
  std::cerr<<"FULL ACK "<<pending<<" tick "<<a->observedTick<<" "<<a->result<<" "<<purpose<<'\n';pending=0;
 }
 // Observe every held native tick; make at most one decision each ten ticks.
 if(now%10!=0)return;
 zombies=AvZNext::PrivateCurrentZombieArray();actions();
}
}
void AScript(){static ATickRunner r;r.Start(step,ATickRunner::ONLY_FIGHT,-1);}
