// Trusted user script links this separate observed-frame runner. No original-game memory access.
#include <avz.h>
#include <sstream>
#include <locale>
#include <string>
#include <set>
#include <cstdlib>

void AScript();
namespace {
using AvZNext::Detail::Frame;

std::string line(){
    std::string s;
    if(!std::getline(std::cin,s)||s.size()>512)throw std::runtime_error("truncated/oversize frame line");
    if(!s.empty()&&s.back()=='\r')s.pop_back();
    return s;
}
template<class... T>
void fields(const std::string& text,const char* tag,T&... vals){
    std::istringstream in(text);in.imbue(std::locale::classic());std::string actual;
    if(!(in>>actual)||actual!=tag||!((in>>vals)&&...))throw std::runtime_error("malformed frame line");
    std::string excess;if(in>>excess)throw std::runtime_error("unexpected frame fields");
}
void require(bool test){if(!test)throw std::runtime_error("frame value out of range or duplicate");}
bool cardProofProfile(){const char* value=std::getenv("PVZ_AVZ2_CARD_PROOF");return value&&std::string_view(value)=="1";}
bool seedBaseProfile(){const char* value=std::getenv("PVZ_AVZ2_SEED_BASE");return value&&std::string_view(value)=="1";}
bool separateSeedCost(){const char* value=std::getenv("PVZ_AVZ2_SEED_COST");return value&&std::string_view(value)=="1";}
bool originalHudProfile(){const char* value=std::getenv("PVZ_AVZ2_ORIGINAL_HUD");return value&&std::string_view(value)=="1";}
bool originalZombieExtrasProfile(){const char* value=std::getenv("PVZ_AVZ2_ORIGINAL_ZOMBIE_EXTRAS");return value&&std::string_view(value)=="1";}
bool originalFullGridProfile(){const char* value=std::getenv("PVZ_AVZ2_ORIGINAL_FULL_GRID");return value&&std::string_view(value)=="1";}
bool originalFullPlantsProfile(){const char* v=std::getenv("PVZ_AVZ2_ORIGINAL_FULL_PLANTS");return v&&std::string_view(v)=="1";}
bool originalPlantLookupProfile(){const char* v=std::getenv("PVZ_AVZ2_ORIGINAL_PLANT_LOOKUP");return v&&std::string_view(v)=="1";}
bool originalFullZombieProfile(){const char* value=std::getenv("PVZ_AVZ2_ORIGINAL_FULL_ZOMBIES");return value&&std::string_view(value)=="1";}
bool originalLawnProfile(){const char* value=std::getenv("PVZ_AVZ2_ORIGINAL_COORDS");return value&&std::string_view(value)=="1";}
bool privateWavelengthProfile(){const char* value=std::getenv("PVZ_AVZ2_PRIVATE_WAVELENGTH");return value&&std::string_view(value)=="1";}
bool privateExactRosterProfile(){const char* value=std::getenv("PVZ_AVZ2_PRIVATE_EXACT_ROSTER");return value&&std::string_view(value)=="1";}
bool privateRosterProfile(){const char* value=std::getenv("PVZ_AVZ2_PRIVATE_ROSTER");return value&&std::string_view(value)=="1";}
bool privateExitProfile(){const char* value=std::getenv("PVZ_AVZ2_ORIGINAL_PRIVATE_EXIT_OBSERVATION");return value&&std::string_view(value)=="1";}
bool privateScenarioProfile(){const char* value=std::getenv("PVZ_AVZ2_PRIVATE_SCENARIO");return value&&std::string_view(value)=="1";}
bool privateEntityProfile(){const char* value=std::getenv("PVZ_AVZ2_PRIVATE_ENTITIES");return value&&std::string_view(value)=="1";}
bool privateAvzProfile(){const char* value=std::getenv("PVZ_AVZ2_PRIVATE_COMPAT");return value&&std::string_view(value)=="1";}
bool survivalRoundProfile(){const char* value=std::getenv("PVZ_AVZ2_SURVIVAL_ROUND");return value&&std::string_view(value)=="1";}
bool cobCountdownProfile(){const char* value=std::getenv("PVZ_AVZ2_COB_COUNTDOWN");return value&&std::string_view(value)=="1";}
bool cobStateProfile(){const char* value=std::getenv("PVZ_AVZ2_COB_STATE");return value&&std::string_view(value)=="1";}
bool plantEffectProfile(){const char* value=std::getenv("PVZ_AVZ2_PLANT_EFFECTS");return value&&std::string_view(value)=="1";}
Frame readFrame(const std::string& head){
    Frame f;int sun,rows,scene,hidden,nseed,nplant,nzombie,nack;
    fields(head,"FRAME",f.epoch,f.tick,f.wave,f.anchor,f.lead,sun,rows,scene,hidden,nseed,nplant,nzombie,nack);
    require(f.epoch>=0&&f.tick>=0&&f.wave>=0&&f.wave<=999&&f.anchor>=-1&&f.anchor<=f.tick&&
            f.lead>=-1&&f.lead<=1800&&sun>=0&&rows>=1&&rows<=6&&scene>=-1&&scene<=5&&
            (hidden==0||hidden==1)&&nseed>=0&&nseed<=10&&nplant>=0&&nplant<=16384&&
            nzombie>=0&&nzombie<=16384&&(!hidden||!nzombie)&&nack>=0&&nack<=256);
    const bool fogObservations=scene!=3||(privateScenarioProfile()&&AvZNext::Detail::privateScopedModsIntent&&(*AvZNext::Detail::privateScopedModsIntent&2));
    std::set<int> slots,plantIds,zombieIds;
    for(int i=0;i<nseed;i++){
        int slot,type,ready,cd;
        fields(line(),"S",slot,type,ready,cd);
        require(slot>=1&&slot<=10&&slots.insert(slot).second&&type>=-1&&type<=87&&
                (ready==0||ready==1)&&cd>=0);
        // Existing game seed wire uses AvZ1 ids (imitator starts at 48).
        f.seeds.emplace_back(slot-1,type>=48?type+1:type,ready!=0,cd);
    }
    for(int i=0;i<nplant;i++){
        int id,type,row,col,hp,asleep;
        fields(line(),"P",id,type,row,col,hp,asleep);
        require(id>=0&&plantIds.insert(id).second&&type>=0&&type<=95&&row>=1&&row<=rows&&col>=1&&col<=9&&
                (asleep==0||asleep==1));
        f.plants.emplace_back(id,type,row-1,col-1,hp,asleep!=0);
    }
    for(int i=0;i<nzombie;i++){
        int id,type,row,hp;float x;
        fields(line(),"Z",id,type,row,x,hp);
        require(id>=0&&zombieIds.insert(id).second&&type>=0&&type<=99&&row>=1&&row<=rows&&std::isfinite(x));
        f.zombies.emplace_back(id,type,row-1,x,hp);
    }
    for(int i=0;i<nack;i++){
        AvZNext::Receipt a;
        fields(line(),"R",a.id,a.result,a.observedTick);
        require(a.id>0&&!a.result.empty()&&a.result.size()<=100&&a.observedTick>=-1&&a.observedTick<=f.tick);
        f.acks.push_back(std::move(a));
    }
    auto tail=line();
    if(tail.starts_with("DROPS ")){
        int ok,n;fields(tail,"DROPS",ok,n);require((ok==0||ok==1)&&n>=0&&n<=256&&(ok||n==0));
        f.dropsAvailable=ok!=0;std::set<int> seen;
        for(int i=0;i<n;i++){int id,type;float x,y;fields(line(),"D",id,type,x,y);
            require(id>=0&&seen.insert(id).second&&((type>=1&&type<=6)||type==17||type==23)&&std::isfinite(x)&&std::isfinite(y));
            f.items.emplace_back(id,type,x,y,f.epoch,f.tick);
        }
        tail=line();
    }
    if(tail.starts_with("ITEMS ")){
        int available,count;fields(tail,"ITEMS",available,count);
        require((available==0||available==1)&&count>=0&&count<=108&&(!count||available)&&(!available||!hidden)&&(!available||fogObservations));
        f.placeItemsAvailable=available!=0;
        std::set<int> cells;
        for(int i=0;i<count;i++){
            int type,row,col,value;fields(line(),"I",type,row,col,value);
            require((type==2||type==3)&&row>=1&&row<=rows&&col>=1&&col<=9&&
                cells.insert(type*100+(row-1)*9+col-1).second&&
                (type==2?(value==-1||(value>=1&&value<=18000)):value==-1));
            f.placeItems.emplace_back(type,row-1,col-1,value);
        }
        tail=line();
    }
    if(tail.starts_with("SEEDCD ")){
        int count;fields(tail,"SEEDCD",count);
        require(count==nseed);
        std::set<int> cdSlots;
        for(int i=0;i<count;i++){
            int slot,active,initial,elapsed;fields(line(),"CD",slot,active,initial,elapsed);
            require(slots.count(slot)&&cdSlots.insert(slot).second);
            auto it=std::find_if(f.seeds.begin(),f.seeds.end(),[&](const ASeed& s){return s.Index()==slot-1;});
            require(it!=f.seeds.end());
            bool unknown=active==-1&&initial==-1&&elapsed==-1;
            require(unknown||((active==0||active==1)&&initial>=0&&initial<INT_MAX&&elapsed>=0&&elapsed<=initial&&it->CardType()>=0));
            if(!unknown)*it=ASeed(it->Index(),it->CardType(),it->CanPickUp(),it->RemainingCooldown(),active!=0,initial,elapsed);
        }
        tail=line();
    }
    if(tail.starts_with("ZDETAIL ")){
        int count;fields(tail,"ZDETAIL",count);
        require(count==nzombie&&count>=0&&count<=256&&(!count||(!hidden&&fogObservations)));
        std::vector<AZombie> detail;
        detail.reserve(static_cast<std::size_t>(count));
        for(int i=0;i<count;i++){
            int id,age,slow,freeze,fixation;fields(line(),"ZD",id,age,slow,freeze,fixation);
            const AZombie& z=f.zombies[static_cast<std::size_t>(i)];
            require(id==z.Id()&&age>=-1&&slow>=-1&&freeze>=-1&&fixation>=-1);
            detail.emplace_back(id,z.Type(),z.Row(),z.Abscissa(),z.Hp(),age,slow,freeze,fixation);
        }
        f.zombies.swap(detail);tail=line();
    }
    if(tail.starts_with("ZSTATE ")){
        int count;fields(tail,"ZSTATE",count);
        require(count==nzombie&&count>=0&&count<=256&&(!count||(!hidden&&fogObservations)));
        std::vector<AZombie> stateRows;
        stateRows.reserve(static_cast<std::size_t>(count));
        for(int i=0;i<count;i++){
            int id,state,cd;float y,rate;
            fields(line(),"ZS",id,y,state,cd,rate);
            const AZombie& z=f.zombies[static_cast<std::size_t>(i)];
            require(id==z.Id()&&std::isfinite(y)&&0<=y&&y<600&&state>=-1&&state<=95&&
                (cd==-1||(state==16&&cd>=0&&cd<=110))&&std::isfinite(rate)&&
                (rate==-1||((state==16||state==70)&&rate>=0&&rate<=1)));
            stateRows.emplace_back(z,y,state,cd,rate,f.epoch,f.tick);
        }
        f.zombies.swap(stateRows);tail=line();
    }
    if(tail.starts_with("ZGEOM ")){
        int count;fields(tail,"ZGEOM",count);
        require(count==nzombie&&count>=0&&count<=256&&(!count||(!hidden&&fogObservations)));
        std::vector<AZombie> detail;detail.reserve(static_cast<std::size_t>(count));
        auto offset=[](int x){return x>=-4096&&x<=4096;};
        auto width=[](int x){return x>=0&&x<=4096;};
        for(int i=0;i<count;i++){
            int id,available;AZombie::HorizontalGeometry g{};
            fields(line(),"ZG",id,available,g.attackAbscissa,g.attackWidth,g.bulletAbscissa,g.hurtWidth,
                g.effectiveAttackLeft,g.effectiveAttackWidth,g.effectiveHurtLeft,g.effectiveHurtWidth);
            const auto& z=f.zombies[static_cast<std::size_t>(i)];
            require(id==z.Id()&&(available==0||available==1));
            require(available?(offset(g.attackAbscissa)&&width(g.attackWidth)&&offset(g.bulletAbscissa)&&width(g.hurtWidth)&&
                offset(g.effectiveAttackLeft)&&width(g.effectiveAttackWidth)&&offset(g.effectiveHurtLeft)&&width(g.effectiveHurtWidth)):
                (g.attackAbscissa==0&&g.attackWidth==0&&g.bulletAbscissa==0&&g.hurtWidth==0&&g.effectiveAttackLeft==0&&
                 g.effectiveAttackWidth==0&&g.effectiveHurtLeft==0&&g.effectiveHurtWidth==0));
            detail.emplace_back(z.WithGeometry(available?std::optional<AZombie::HorizontalGeometry>(g):std::nullopt));
        }
        f.zombies.swap(detail);tail=line();
    }
    if(tail.starts_with("REJECT ")){
        int count;fields(tail,"REJECT",count);require(count>=0&&count<=10);
        std::set<int> selected;
        for(const auto& s:f.seeds){
            int type=s.Type()==AIMITATOR?s.ImitatorType():s.Type();
            if(type>=0&&type<48)selected.insert(type);
        }
        for(int i=0;i<count;i++){
            int type;std::string cells;fields(line(),"PR",type,cells);
            require(selected.count(type)&&cells.size()==static_cast<std::size_t>(rows*9)&&
                cells.find_first_not_of("0123456789ABCD?")==std::string::npos&&
                f.plantReject.emplace(type,std::move(cells)).second);
        }
        tail=line();
    }
    if(tail.starts_with("GRIDCD ")){
        std::string columns;int count;fields(tail,"GRIDCD",columns,count);
        require(columns.size()==9&&std::all_of(columns.begin(),columns.end(),[](char c){return c=='0'||c=='1';})&&
                count>=0&&count<=rows*9);
        for(int i=0;i<count;i++){
            int row,col,ice,crater;fields(line(),"GC",row,col,ice,crater);
            require(row>=1&&row<=rows&&col>=1&&col<=9&&columns[col-1]=='1'&&
                ice>=0&&ice<=3000&&crater>=0&&crater<=18000);
            auto& cell=f.gridCooldown[static_cast<std::size_t>((row-1)*9+col-1)];
            require(!cell);cell=AvZNext::ObservedGridCooldown{ice,crater};
        }
        tail=line();
    }
    if(tail.starts_with("ENTITYHP ")){
        int np,nz;fields(tail,"ENTITYHP",np,nz);
        require(np==nplant&&nz==nzombie&&np>=0&&np<=256&&nz>=0&&nz<=256&&(!nz||(!hidden&&fogObservations)));
        std::vector<APlant> plants;plants.reserve(static_cast<std::size_t>(np));
        std::vector<AZombie> zombies;zombies.reserve(static_cast<std::size_t>(nz));
        auto nullable=[](int i)->std::optional<int>{return i>=0?std::optional<int>(i):std::nullopt;};
        for(int i=0;i<np;i++){
            int id,maximum;fields(line(),"PH",id,maximum);
            const auto& p=f.plants[static_cast<std::size_t>(i)];
            require(id==p.Id()&&maximum>=-1&&(maximum==-1||(maximum>0&&maximum>=p.Hp())));
            plants.emplace_back(p.WithHpMax(nullable(maximum)));
        }
        for(int i=0;i<nz;i++){
            int id,one,two;fields(line(),"ZH",id,one,two);
            const auto& z=f.zombies[static_cast<std::size_t>(i)];
            require(id==z.Id()&&one>=-1&&two>=-1);
            zombies.emplace_back(z.WithArmor(nullable(one),nullable(two)));
        }
        f.plants.swap(plants);f.zombies.swap(zombies);tail=line();
    }
    if(tail.starts_with("PGEOM ")){
        int count;fields(tail,"PGEOM",count);require(count==nplant&&count>=0&&count<=256);
        std::vector<APlant> plants;plants.reserve(static_cast<std::size_t>(count));
        for(int i=0;i<count;i++){
            int id,known,left,width;fields(line(),"PG",id,known,left,width);
            const auto& p=f.plants[static_cast<std::size_t>(i)];
            require(id==p.Id()&&(known==0||known==1)&&
                (known?(left>=-4096&&left<=4096&&width>=0&&width<=4096):(left==0&&width==0)));
            plants.emplace_back(p.WithHorizontalDefense(known?std::optional<APlant::HorizontalDefense>({left,width}):std::nullopt));
        }
        f.plants.swap(plants);tail=line();
    }
    if(tail.starts_with("PPOS ")){
        int count;fields(tail,"PPOS",count);require(count==nplant&&count>=0&&count<=256);
        std::vector<APlant> plants;plants.reserve(static_cast<std::size_t>(count));
        for(int i=0;i<count;++i){
            int id,known,x,y;fields(line(),"PP",id,known,x,y);
            const auto& p=f.plants[static_cast<std::size_t>(i)];
            require(id==p.Id()&&(known==0||known==1)&&
                (known?(x>=-4096&&x<=4096&&y>=-4096&&y<=4096):(x==0&&y==0)));
            plants.emplace_back(p.WithPosition(known?std::optional<std::pair<int,int>>({x,y}):std::nullopt));
        }
        f.plants.swap(plants);tail=line();
    }
    if(tail.starts_with("GCENTERS ")){
        int count;fields(tail,"GCENTERS",count);require(count==rows*9&&count>=45&&count<=54);
        for(int i=0;i<count;++i){
            int row,col,known,x,y;fields(line(),"GCEN",row,col,known,x,y);
            require(row==i/9+1&&col==i%9+1&&(known==0||known==1)&&
                (known?(x>=-4096&&x<=4096&&y>=-4096&&y<=4096):(x==0&&y==0)));
            if(known)f.gridCenters[static_cast<std::size_t>(i)]=std::pair<int,int>{x,y};
        }
        tail=line();
    }
    if(tail.starts_with("COBS ")){
        int count;fields(tail,"COBS",count);require(count>=0&&count<=nplant);
        std::map<int,std::optional<bool>> ready;
        for(int i=0;i<count;++i){int id,value;fields(line(),"CB",id,value);require(value>=-1&&value<=1&&ready.emplace(id,value<0?std::nullopt:std::optional<bool>(value==1)).second);}
        std::vector<APlant> plants;plants.reserve(f.plants.size());int known=0;
        for(auto& p:f.plants){auto it=ready.find(p.Id());if(p.Type()==ACOB_CANNON){require(it!=ready.end());++known;plants.emplace_back(p.WithCobReady(it->second));}
            else {require(it==ready.end());plants.emplace_back(p);}}
        require(known==count);f.plants.swap(plants);f.cobReadyAvailable=true;tail=line();
    }
    if(tail.starts_with("COBSTATE ")){
        int count;fields(tail,"COBSTATE",count);require(cobStateProfile()&&f.cobReadyAvailable&&count>=0&&count<=nplant);
        std::map<int,std::optional<int>> states;
        for(int i=0;i<count;++i){
            int id,value;fields(line(),"CSTATE",id,value);
            require((value==-1||(value>=35&&value<=38))&&states.emplace(id,value<0?std::nullopt:std::optional<int>(value)).second);
        }
        std::vector<APlant> plants;plants.reserve(f.plants.size());int known=0;
        for(const auto& p:f.plants){
            auto it=states.find(p.Id());
            if(p.Type()==ACOB_CANNON){
                require(it!=states.end());const auto ready=p.ObservedCobReady();const auto value=it->second;
                require((!value||ready.has_value())&&(!ready.value_or(false)||value==37));
                ++known;plants.emplace_back(p.WithCobState(value));
            }else{require(it==states.end());plants.emplace_back(p);}
        }
        require(known==count);f.plants.swap(plants);f.cobStateAvailable=true;tail=line();
    }
    if(tail.starts_with("COBCOUNT ")){
        int count;fields(tail,"COBCOUNT",count);require(cobCountdownProfile()&&f.cobStateAvailable&&count>=0&&count<=nplant);
        std::map<int,std::optional<int>> values;
        for(int i=0;i<count;++i){
            int id,value;fields(line(),"CCNT",id,value);
            require(value>=-1&&value<=3000&&values.emplace(id,value<0?std::nullopt:std::optional<int>(value)).second);
        }
        std::vector<APlant> plants;plants.reserve(f.plants.size());int known=0;
        for(const auto& p:f.plants){auto it=values.find(p.Id());
            if(p.Type()==ACOB_CANNON){
                require(it!=values.end());const auto value=it->second;
                require(!value||(p.ObservedCobReady().has_value()&&p.ObservedCobState()==35));
                ++known;plants.emplace_back(p.WithCobStateCountdown(value));
            }else{require(it==values.end());plants.emplace_back(p);}
        }
        require(known==count);f.plants.swap(plants);f.cobStateCountdownAvailable=true;tail=line();
    }
    if(tail.starts_with("COBCD ")){
        int count;fields(tail,"COBCD",count);require(f.cobReadyAvailable&&count>=0&&count<=nplant);
        std::map<int,std::optional<int>> cooldown;
        for(int i=0;i<count;++i){
            int id,value;fields(line(),"CC",id,value);
            require(value>=-1&&value<=7000&&cooldown.emplace(id,value<0?std::nullopt:std::optional<int>(value)).second);
        }
        std::vector<APlant> plants;plants.reserve(f.plants.size());int known=0;
        for(auto& p:f.plants){
            auto it=cooldown.find(p.Id());
            if(p.Type()==ACOB_CANNON){
                require(it!=cooldown.end());
                auto value=it->second;auto ready=p.ObservedCobReady();
                require(!value||(ready.has_value()&&(*value==0)==*ready));
                ++known;plants.emplace_back(p.WithCobCooldown(value));
            }else{require(it==cooldown.end());plants.emplace_back(p);}
        }
        require(known==count);f.plants.swap(plants);f.cobCooldownAvailable=true;tail=line();
    }
    if(tail.starts_with("COST ")){
        int count;fields(tail,"COST",count);require((f.cobCooldownAvailable||separateSeedCost())&&count==nseed);
        std::set<int> seen;
        for(int i=0;i<count;++i){
            int slot,value;fields(line(),"CS",slot,value);
            require(slots.count(slot)&&seen.insert(slot).second&&value>=-1&&value<=100000);
            auto it=std::find_if(f.seeds.begin(),f.seeds.end(),[&](const ASeed& p){return p.Index()==slot-1;});
            require(it!=f.seeds.end()&&(value<0||it->CardType()>=0));
            *it=it->WithCost(value<0?std::nullopt:std::optional<int>(value));
        }
        f.seedCostAvailable=true;tail=line();
    }
    if(tail.starts_with("SEEDBASE ")){
        int count;fields(tail,"SEEDBASE",count);require(seedBaseProfile()&&count==nseed);
        std::set<int> seen;
        for(int i=0;i<count;i++){
            int slot,value;fields(line(),"SB",slot,value);
            require(slots.count(slot)&&seen.insert(slot).second&&value>=-1&&value<=100000);
            auto it=std::find_if(f.seeds.begin(),f.seeds.end(),[&](const ASeed& p){return p.Index()==slot-1;});
            require(it!=f.seeds.end()&&(value<0||it->CardType()>=0));
            *it=it->WithBaseRecharge(value<0?std::nullopt:std::optional<int>(value));
        }
        f.seedBaseAvailable=true;tail=line();
    }
    if(tail.starts_with("EFFECTS ")){
        int n;fields(tail,"EFFECTS",n);require(plantEffectProfile()&&n>=0&&n<=128);
        long long last=0;
        for(int i=0;i<n;++i){
            AvZNext::ObservedPlantEffect e;
            fields(line(),"EF",e.sequence,e.identity,e.type,e.row,e.col,e.tick);
            require(e.sequence>last&&e.identity>=0&&AvZNext::Detail::Runtime::ashType(e.type)&&e.row>=1&&e.row<=rows&&e.col>=1&&e.col<=9&&e.tick>=0&&e.tick<=f.tick);
            f.plantEffects.push_back(e);last=e.sequence;
        }
        f.plantEffectsAvailable=true;tail=line();
    }
    if(tail.starts_with("BOARDKEYS ")){
        int count;fields(tail,"BOARDKEYS",count);auto& rt=AvZNext::Detail::r();
        require(rt.boardKeysEnabled&&count>=0&&count<=36);
        for(int i=0;i<count;i++){int code;fields(line(),"BK",code);require(rt.subscribedBoardKeys.contains(code)&&f.boardKeys.insert(code).second);}
        f.boardKeysAvailable=true;tail=line();
    }
    if(tail.starts_with("BOARDMOUSE ")){
        int count;fields(tail,"BOARDMOUSE",count);auto& rt=AvZNext::Detail::r();
        require(rt.boardMouseEnabled&&f.boardKeysAvailable&&count==static_cast<int>(f.boardKeys.size()));
        for(int i=0;i<count;i++){int code,row,col;fields(line(),"BM",code,row,col);require(f.boardKeys.contains(code)&&((row==-1&&col==-1)||(row>=1&&row<=rows&&col>=50&&col<=949))&&f.boardMouse.emplace(code,std::make_pair(row,col)).second);}
        f.boardMouseAvailable=true;tail=line();
    }
    if(tail.starts_with("CARDPROOF ")){
        int count;fields(tail,"CARDPROOF",count);require(cardProofProfile()&&count>=0&&count<=nack);
        std::set<long long> seen;
        for(int i=0;i<count;i++){
            long long req;int id;fields(line(),"CP",req,id);require(req>0&&id>=0&&seen.insert(req).second);
            auto it=std::find_if(f.acks.begin(),f.acks.end(),[&](const auto& a){return a.id==req;});
            require(it!=f.acks.end()&&it->result=="planted"&&it->observedTick>=0);
            require(std::any_of(f.plants.begin(),f.plants.end(),[&](const auto& p){return p.Id()==id;}));
            it->plantIdentity=id;
        }
        f.cardProofAvailable=true;tail=line();
    }
    if(tail.starts_with("SURVROUND ")){
        int value;fields(tail,"SURVROUND",value);require(survivalRoundProfile()&&value>=-1);
        f.survivalRoundAvailable=true;if(value>=0)f.survivalRound=value;tail=line();
    }
    if(tail.starts_with("PRIVATEWAVE ")){
        int count,refresh;
        fields(tail,"PRIVATEWAVE",count,refresh);
        require(privateAvzProfile()&&count>=1&&count<=100&&f.wave<=count&&refresh>=-1);
        f.privateRefresh=refresh;
        f.privateWavePlan.reserve(static_cast<std::size_t>(count)*50);
        for(int row=0;row<count;row++){
            std::istringstream in(line());in.imbue(std::locale::classic());std::string tag;int index;
            require(static_cast<bool>(in>>tag>>index)&&tag=="PW"&&index==row);
            bool end=false;
            for(int j=0;j<50;j++){
                int type;require(static_cast<bool>(in>>type)&&type>=-1&&type<=32&&(!end||type==-1));
                if(type==-1)end=true;
                f.privateWavePlan.push_back(type<0?std::numeric_limits<std::uint32_t>::max():static_cast<std::uint32_t>(type));
            }
            std::string excess;require(!(in>>excess));
        }
        tail=line();
    }
    if(tail.starts_with("PRIVATEENTITY ")){
        int np,nz;fields(tail,"PRIVATEENTITY",np,nz);
        require(privateAvzProfile()&&privateEntityProfile()&&np>=0&&np<=16384&&nz>=0&&nz<=16384);
        std::set<int> pids,zids;
        for(int i=0;i<np;i++){
            AvZNext::PrivatePlantObservation p{};
            fields(line(),"PE",p.id,p.type,p.row,p.col,p.hp,p.recentlyEaten);
            require(p.id>=0&&pids.insert(p.id).second&&p.type>=0&&p.type<=95&&p.row>=0&&p.row<rows&&p.col>=0&&p.col<9&&p.hp>0&&p.recentlyEaten>=0);f.privatePlants.push_back(p);
        }
        for(int i=0;i<nz;i++){
            AvZNext::PrivateZombieObservation z{};
            auto raw=line();
            if(raw.starts_with("PZD ")){
                AvZNext::PrivateZombieObservation::Details d{};AZombie::HorizontalGeometry g{};int yKnown=0,geom=0;
                fields(raw,"PZD",z.id,z.type,z.row,z.x,z.hp,z.maxHp,z.age,z.speed,z.fromWave,z.oneHp,z.twoHp,
                    d.state,d.countdown,d.slow,d.freeze,d.fixation,yKnown,d.y,d.rate,geom,
                    g.attackAbscissa,g.attackWidth,g.bulletAbscissa,g.hurtWidth,g.effectiveAttackLeft,g.effectiveAttackWidth,g.effectiveHurtLeft,g.effectiveHurtWidth);
                require(z.oneHp>=0&&z.twoHp>=0&&d.state>=-1&&d.state<=95&&d.countdown>=-1&&d.slow>=-1&&d.freeze>=-1&&d.fixation>=-1&&
                    (yKnown==0||yKnown==1)&&std::isfinite(d.y)&&std::abs(d.y)<=100000&&(yKnown||d.y==0)&&
                    std::isfinite(d.rate)&&(d.rate==-1||(d.rate>=0&&d.rate<=1))&&(geom==0||geom==1));
                std::array<int,8> values={g.attackAbscissa,g.attackWidth,g.bulletAbscissa,g.hurtWidth,g.effectiveAttackLeft,g.effectiveAttackWidth,g.effectiveHurtLeft,g.effectiveHurtWidth};
                for(std::size_t j=0;j<values.size();++j)require(geom?(values[j]>=((j%2)?0:-4096)&&values[j]<=4096):values[j]==0);
                d.yKnown=yKnown==1;d.epoch=f.epoch;d.tick=f.tick;if(geom)d.geometry=g;z.details=std::move(d);
            }else if(raw.starts_with("PZH ")){fields(raw,"PZH",z.id,z.type,z.row,z.x,z.hp,z.maxHp,z.age,z.speed,z.fromWave,z.oneHp,z.twoHp);require(z.oneHp>=0&&z.twoHp>=0);}
            else fields(raw,"PZ",z.id,z.type,z.row,z.x,z.hp,z.maxHp,z.age,z.speed,z.fromWave);
            require(z.id>=0&&zids.insert(z.id).second&&z.type>=0&&z.type<=99&&z.row>=0&&z.row<rows&&z.hp>0&&z.maxHp>=0&&z.age>=0&&z.fromWave>=0&&std::isfinite(z.x)&&std::isfinite(z.speed));f.privateZombies.push_back(z);
        }
        f.privateEntitiesAvailable=true;tail=line();
    }
    if(tail.starts_with("PRIVATEPLANTS ")){
        require(originalFullPlantsProfile()&&originalPlantLookupProfile()&&privateAvzProfile()&&privateEntityProfile()&&originalLawnProfile()&&f.privateEntitiesAvailable);
        long long epoch;int tick,count;fields(tail,"PRIVATEPLANTS",epoch,tick,count);
        require(epoch==f.epoch&&tick==f.tick&&count>=0&&count<=16384&&static_cast<std::size_t>(count)==f.privatePlants.size());
        auto coord=[](int v){return v>=-4096&&v<=4096;};
        auto extent=[](int v){return v>=0&&v<=4096;};
        for(int i=0;i<count;++i){
            const auto& n=f.privatePlants[static_cast<std::size_t>(i)];
            int id,asleep,mk,m,pk,x,y,rk,l,t,w,h,state,cd;
            fields(line(),"PPD",id,asleep,mk,m,pk,x,y,rk,l,t,w,h,state,cd);
            require(id==n.id&&(asleep==0||asleep==1)&&((mk==0&&m==0)||(mk==1&&m>0))&&
                ((pk==0&&x==0&&y==0)||(pk==1&&coord(x)&&coord(y)))&&
                ((rk==0&&l==0&&t==0&&w==0&&h==0)||(rk==1&&coord(l)&&coord(t)&&extent(w)&&extent(h)))&&
                (state==-1||(n.type==ACOB_CANNON&&state>=35&&state<=38))&&cd>=-1&&(state!=-1||cd==-1));
            auto p=APlant(n.id,n.type,n.row,n.col,n.hp,asleep==1)
                .WithHpMax(mk?std::optional<int>(m):std::nullopt)
                .WithPosition(pk?std::optional(std::pair{x,y}):std::nullopt)
                .WithHorizontalDefense(rk?std::optional(APlant::HorizontalDefense{l,w}):std::nullopt)
                .WithCobState(state>=0?std::optional<int>(state):std::nullopt)
                .WithCobStateCountdown(cd>=0?std::optional<int>(cd):std::nullopt);
            for(const auto& shown:f.plants)if(shown.Id()==id){
                require(shown.Type()==n.type&&shown.Row()==n.row&&shown.Col()==n.col&&shown.Hp()==n.hp&&shown.IsSleeping()==(asleep==1));
                require(!shown.HasHpMax()||(mk&&shown.HpMax()==m));
                if(auto pos=shown.ObservedPosition())require(pk&&pos->first==x&&pos->second==y);
                if(auto g=shown.ObservedHorizontalDefense())require(rk&&g->effectiveDefenseLeft==l&&g->effectiveDefenseWidth==w);
                if(auto c=shown.ObservedCobState())require(*c==state);
                if(auto c=shown.ObservedCobStateCountdown())require(*c==cd);
                f.originalFullPlants.emplace_back(p.WithCobReady(shown.ObservedCobReady()).WithCobCooldown(shown.ObservedCobCooldown()));
                break;
            }
            if(f.originalFullPlants.size()==static_cast<std::size_t>(i))f.originalFullPlants.emplace_back(p);
        }
        f.originalFullPlantView=true;tail=line();
    }
    if(tail.starts_with("PRIVATEZEXTRAS ")){
        require(originalZombieExtrasProfile()&&originalFullZombieProfile()&&privateAvzProfile()&&privateEntityProfile()&&originalLawnProfile()&&f.privateEntitiesAvailable);
        long long epoch;int tick,count;fields(tail,"PRIVATEZEXTRAS",epoch,tick,count);
        require(epoch==f.epoch&&tick==f.tick&&count>=0&&count<=16384&&static_cast<std::size_t>(count)==f.privateZombies.size());
        for(int i=0;i<count;++i){
            int id,hk,h,bk,b,ak,a,e;fields(line(),"PZX",id,hk,h,bk,b,ak,a,e);
            auto& z=f.privateZombies[static_cast<std::size_t>(i)];
            auto valid=[](int k,int v,int minimum){return (k==0&&v==0)||(k==1&&v>=minimum&&v<=4096);};
            require(id==z.id&&z.details.has_value()&&valid(hk,h,0)&&valid(bk,b,-4096)&&valid(ak,a,-4096)&&(e==0||e==1));
            z.originalExtra=AZombie::OriginalExtra{hk?std::optional<int>(h):std::nullopt,bk?std::optional<int>(b):std::nullopt,
                ak?std::optional<int>(a):std::nullopt,e==1,f.epoch,f.tick};
        }
        f.originalZombieExtrasAvailable=true;tail=line();
    }
    if(tail.starts_with("PRIVATEGRID ")){
        require(originalFullGridProfile()&&privateAvzProfile()&&originalLawnProfile());
        long long epoch;int tick,count;fields(tail,"PRIVATEGRID",epoch,tick,count);
        require(epoch==f.epoch&&tick==f.tick&&count==rows*9&&count>=45&&count<=54);
        for(int i=0;i<count;++i){
            int row,col,x,y;fields(line(),"PGCEN",row,col,x,y);
            require(row==i/9+1&&col==i%9+1&&x>=-4096&&x<=4096&&y>=-4096&&y<=4096);
            const auto p=std::pair<int,int>{x,y};
            auto publicCenter=f.gridCenters[static_cast<std::size_t>(i)];
            require(!publicCenter||*publicCenter==p);
            f.originalFullGridCenters[static_cast<std::size_t>(i)]=p;
        }
        f.originalFullGridAvailable=true;tail=line();
    }
    if(tail.starts_with("HUDMAP ")){
        require(originalHudProfile()&&originalLawnProfile());AvZNext::OriginalHudMap m{};
        fields(tail,"HUDMAP",m.boardX,m.boardY,m.boardScale,m.canvasWidth,m.canvasHeight,m.screenWidth,m.screenHeight,m.screenScale,m.screenX,m.screenY);
        require(m.boardX>=-4096&&m.boardX<=4096&&m.boardY>=-4096&&m.boardY<=4096&&std::isfinite(m.boardScale)&&m.boardScale>=.1f&&m.boardScale<=4.f&&
            m.canvasWidth>0&&m.canvasWidth<=8192&&m.canvasHeight>0&&m.canvasHeight<=8192&&m.screenWidth>0&&m.screenWidth<=16384&&m.screenHeight>0&&m.screenHeight<=16384&&
            std::isfinite(m.screenScale)&&m.screenScale>=.01f&&m.screenScale<=16.f&&m.screenX>=0&&m.screenX<=m.screenWidth&&m.screenY>=0&&m.screenY<=m.screenHeight);
        f.originalHudMap=m;tail=line();
    }
    require(tail=="END"&&(!originalFullPlantsProfile()||f.originalFullPlantView)&&(!originalZombieExtrasProfile()||f.originalZombieExtrasAvailable)&&(!originalFullGridProfile()||f.originalFullGridAvailable)&&(!originalHudProfile()||f.originalHudMap.has_value())&&(!privateEntityProfile()||f.privateEntitiesAvailable)&&(!privateAvzProfile()||f.privateRefresh.has_value())&&(!cardProofProfile()||f.cardProofAvailable)&&(!AvZNext::Detail::r().boardKeysEnabled||f.boardKeysAvailable)&&(!AvZNext::Detail::r().boardMouseEnabled||f.boardMouseAvailable)&&(!separateSeedCost()||f.seedCostAvailable)&&(!seedBaseProfile()||f.seedBaseAvailable)&&(!plantEffectProfile()||f.plantEffectsAvailable)&&(!cobStateProfile()||f.cobStateAvailable)&&(!cobCountdownProfile()||f.cobStateCountdownAvailable)&&(!survivalRoundProfile()||f.survivalRoundAvailable));
    if(originalLawnProfile()){
        // Derive actual board-to-retail lawn origin from the native grid.
        // No guessed padding constant and no change to the native wire.
        require(scene>=0&&scene<=5);
        std::optional<int> origin;int knownColumns=0;std::set<int> colSet;
        for(int row=0;row<rows;++row)for(int col=0;col<9;++col){
            auto value=f.gridCenters[static_cast<std::size_t>(row*9+col)];
            if(!value)continue;
            int inferred=value->first-80*(col+1);
            require(inferred>=-4096&&inferred<=4096&&(!origin||*origin==inferred));
            origin=inferred;colSet.insert(col);
        }
        knownColumns=static_cast<int>(colSet.size());
        require(origin.has_value()&&knownColumns>=2);
        if(f.originalFullGridAvailable)for(int i=0;i<rows*9;++i){
            const auto full=f.originalFullGridCenters[static_cast<std::size_t>(i)];
            require(full&&full->first-80*(i%9+1)==*origin);
        }
        f.originalLawnOffset=origin;
        for(auto& i:f.items)i=i.WithOriginalLawnOffset(*origin);
        std::vector<APlant> plants;plants.reserve(f.plants.size());
        for(const auto& plant:f.plants)plants.emplace_back(plant.WithOriginalLawnOffset(*origin));
        f.plants.swap(plants);
        for(auto& z:f.privateZombies)z.originalXOffset=*origin;
    }
    // Mark capture identity only after all optional detail/geometry/health
    // reconstructions so those immutable value transformations can't lose it.
    std::vector<AZombie> captured;captured.reserve(f.zombies.size());
    for(const auto& z:f.zombies){
        auto copy=(z.Hp()>0&&z.NativeBoardAbscissa()>=0&&z.NativeBoardAbscissa()<800)?z.WithCapturedAlive(f.epoch,f.tick):z;
        captured.emplace_back(copy.WithOriginalLawnOffset(f.originalLawnOffset.value_or(0)));
    }
    if(originalPlantLookupProfile()){
        require(privateAvzProfile()&&privateEntityProfile()&&originalLawnProfile()&&f.privateEntitiesAvailable);
        // The public plant vector keeps its normal dense/ID-sorted order.
        // Resolve actual native list iteration order by stable current IDs;
        // the native wire already contains ordered private entity rows.
        std::map<int,std::size_t> byId;
        for(std::size_t i=0;i<f.plants.size();++i)require(byId.emplace(f.plants[i].Id(),i).second);
        for(const auto& native:f.privatePlants){
            auto it=byId.find(native.id);
            if(it==byId.end()){f.originalPlantUnavailableCells.emplace(native.row,native.col);continue;}
            const auto& p=f.plants[it->second];
            require(p.Type()==native.type&&p.Row()==native.row&&p.Col()==native.col&&p.Hp()==native.hp);
            f.originalPlantOrder.push_back(it->second);byId.erase(it);
        }
        require(byId.empty());f.originalPlantLookup=true;
    }
    if(f.originalFullPlantView){
        require(f.originalPlantLookup&&f.originalLawnOffset.has_value());
        std::vector<APlant> finalized;finalized.reserve(f.originalFullPlants.size());
        for(const auto& p:f.originalFullPlants)finalized.emplace_back(p.WithOriginalLawnOffset(*f.originalLawnOffset).WithPrivateStamp(f.epoch,f.tick));
        f.originalFullPlants.swap(finalized);
    }
    f.zombies.swap(captured);
    if(originalFullZombieProfile()){
        require(privateAvzProfile()&&privateEntityProfile()&&originalLawnProfile()&&f.privateEntitiesAvailable&&f.originalLawnOffset.has_value());
        // Distinct immutable vector; ordinary OBS records and visibility flags
        // remain intact, and action paths are never authorized by this view.
        f.originalFullZombies.reserve(f.privateZombies.size());
        for(const auto& z:f.privateZombies){
            require(z.details.has_value());const auto& d=*z.details;
            AZombie base(z.id,z.type,z.row,z.x,z.hp,z.age,d.slow,d.freeze,d.fixation);
            auto capturedPrivate=AZombie(base,d.yKnown?d.y:-1.f,d.state,d.countdown,d.rate,f.epoch,f.tick)
                .WithArmor(z.oneHp,z.twoHp).WithGeometry(d.geometry).WithOriginalExtra(z.originalExtra).WithOriginalLawnOffset(*f.originalLawnOffset).WithPrivateCapturedAlive(f.epoch,f.tick,d.yKnown,z.fromWave,z.speed);
            f.originalFullZombies.emplace_back(capturedPrivate);
        }
        f.originalFullZombieView=true;
    }
    std::sort(f.seeds.begin(),f.seeds.end(),[](const ASeed& a,const ASeed& b){return a.Index()<b.Index();});
    f.main=AMainObject(sun,f.tick,scene,rows,hidden!=0,ASeedArray(f.seeds,f.epoch,f.tick),f.wave);
    return f;
}
}
// One AScript registration + one observed native fight, using existing protocol records.
static bool runRound(bool first){

        const char* rosterRequested=std::getenv("PVZ_AVZ2_ROSTER");
        const bool roster=rosterRequested&&std::string(rosterRequested)=="1";
        if(roster){
            std::string state;fields(line(),"ROSTER",state);
            AvZNext::Detail::setPreviewRoster(std::move(state));
            if(const char* v=std::getenv("PVZ_AVZ2_RANDOM_LIST");v&&std::string_view(v)=="1"){
                using namespace AvZNext::Detail;
                if(const char* q=std::getenv("PVZ_AVZ2_RANDOM_FIELD_V2");q&&std::string_view(q)=="1"){
                    RandomRosterChooserContext c{};
                    fields(line(),"STARTFIELD2",c.scene,c.boardSession,c.round,c.epoch,c.ticket);
                    require(c.scene>=2&&c.scene<=4&&c.boardSession>0&&c.round>=0&&c.epoch>=0&&c.ticket>0);
                    if(!first){
                        require(priorRandomFieldContext.has_value());
                        const auto& prior=*priorRandomFieldContext;
                        require(c.boardSession==prior.boardSession&&c.scene==prior.scene&&
                                static_cast<long long>(c.round)==static_cast<long long>(prior.round)+1&&c.epoch>prior.epoch&&c.ticket>prior.ticket);
                    }
                    startupFieldScene=c.scene;startupFieldContext=c;priorRandomFieldContext=c;
                }else{
                    if(!first)throw std::runtime_error("persistent random roster requires v2 chooser context");
                    int scene;fields(line(),"STARTFIELD",scene);require(scene>=2&&scene<=4);
                    startupFieldScene=scene;
                }
            }
        }
        if(privateScenarioProfile()){
            int stage;fields(line(),"PRIVATESTART",stage);
            if(!privateAvzProfile()||!roster||stage<0)throw std::runtime_error("private scenario requires native chooser round");
            AvZNext::Detail::privateScenarioRound=stage;
        }
        if(const char* v=std::getenv("PVZ_AVZ2_ORIGINAL_PRIVATE_STARTUP_SUN");v&&std::string_view(v)=="1"){
            if(!privateScenarioProfile()||!AvZNext::Detail::privateScenarioRound)throw std::logic_error("startup sun requires private scenario startup");
            int sun;fields(line(),"PRIVATESTARTSUN",sun);
            if(sun<0)throw std::logic_error("invalid native startup sun");
            AvZNext::Detail::privateStartupSun=sun;
        }
        if(privateRosterProfile()){
            if(!privateScenarioProfile()||!AvZNext::Detail::privateScenarioRound)throw std::logic_error("private roster needs private scenario startup");
            std::istringstream in(line());in.imbue(std::locale::classic());
            std::string tag;int n,lim;
            AvZNext::Detail::PrivateRosterState state;
            if(!(in>>tag>>state.allowed>>n)||tag!="PRIVATEROSTER"||state.allowed.size()!=33||
               state.allowed.find_first_not_of("01")!=std::string::npos||n<0||n>20)
                throw std::runtime_error("invalid native roster proof");
            std::set<int> seen;
            for(int i=0;i<n;i++){int t;if(!(in>>t)||t<0||t>32||!seen.insert(t).second||state.allowed.at(static_cast<std::size_t>(t))!='1')throw std::logic_error("invalid configured roster type");state.configuredTypes.push_back(t);}
            std::sort(state.configuredTypes.begin(),state.configuredTypes.end());
            if(!(in>>lim)||lim<0||lim>8||(lim&&!n))throw std::logic_error("invalid native roster limits");
            for(int i=0;i<lim;i++){
                AvZNext::Detail::PrivateRosterLimit l{};
                if(!(in>>l.wave>>l.type>>l.op>>l.count)||l.wave<1||l.wave>20||!seen.contains(l.type)||
                   (l.op!="=="&&l.op!="!="&&l.op!="<"&&l.op!="<="&&l.op!=">"&&l.op!=">=")||l.count<0||l.count>50)throw std::logic_error("invalid native limit record");
                state.limits.push_back(l);
            }
            std::string extra;if(in>>extra)throw std::runtime_error("extra native roster record");
            AvZNext::Detail::privateRosterState=std::move(state);
        }
        if(privateExactRosterProfile()&&(!privateScenarioProfile()||privateRosterProfile()))throw std::logic_error("exact roster needs separate startup profile");
        AvZNext::Detail::exactRosterEnabled=privateExactRosterProfile();
        if(privateWavelengthProfile()&&!privateScenarioProfile())throw std::logic_error("private wavelength needs dedicated scenario startup");
        AvZNext::Detail::privateWavelengthEnabled=privateWavelengthProfile();
        const char* chooserRequested=std::getenv("PVZ_AVZ2_SELECT_CARDS");
        const bool chooser=chooserRequested&&std::string(chooserRequested)=="1";
        if(chooser&&!roster)throw std::runtime_error("automatic deck requires native preview startup");
        AvZNext::Detail::chooserSelectionEnabled=chooser;
        if(const char* fill=std::getenv("PVZ_AVZ2_DECK_FILL");fill&&std::string(fill)=="1"){
            if(!chooser)throw std::runtime_error("deck fill requires native chooser");
            AvZNext::Detail::deckFillEnabled=true;
        }
        const char* naturalRequested=std::getenv("PVZ_AVZ2_NATURAL_ROSTER_PORT");
        const bool natural=naturalRequested&&std::string(naturalRequested)=="1";
        if(natural&&(!roster||!chooser))throw std::runtime_error("natural roster port requires native preview and chooser");
        AvZNext::Detail::naturalRosterPortEnabled=natural;
        const char* legacyExactRequested=std::getenv("PVZ_AVZ2_LEGACY_EXACT_ROSTER");
        const bool legacyExact=legacyExactRequested&&std::string(legacyExactRequested)=="1";
        if(legacyExact&&(!roster||!chooser||natural||privateAvzProfile()||privateScenarioProfile()||privateExactRosterProfile()))
            throw std::runtime_error("legacy exact roster requires separate roster-only chooser");
#if !defined(PVZNEXT_LEGACY_LIVE_EXACT_ROSTER_PORT) && !defined(PVZNEXT_AVZ2_LIVE_EXACT_ROSTER_PORT)
        if(legacyExact)throw std::runtime_error("worker was not built for legacy exact roster");
#endif
        AvZNext::Detail::liveExactRosterEnabled=legacyExact;
        const char* hooksRequested=std::getenv("PVZ_AVZ2_FIGHT_HOOKS");
        const bool hooks=hooksRequested&&std::string(hooksRequested)=="1";
        AvZNext::Detail::fightHooksEnabled=hooks;
        const char* activeRequested=std::getenv("PVZ_AVZ2_ACTIVE_SCRIPT");
        const bool activeScript=activeRequested&&std::string(activeRequested)=="1";
        if(activeScript&&(!hooks||chooser||roster))
            throw std::runtime_error("active-script requires fight hooks and no chooser/roster startup");
        AvZNext::Detail::activeScriptEnabled=activeScript;
        const char* reloadRequested=std::getenv("PVZ_AVZ2_RELOAD_METADATA");
        const bool reload=reloadRequested&&std::string(reloadRequested)=="1";
        if(reload&&(!hooks||activeScript))throw std::runtime_error("reload requires registration and fight hooks");
        AvZNext::Detail::reloadMetadataEnabled=reload;
        const char* hudRequested=std::getenv("PVZ_AVZ2_SCRIPT_HUD");
        const bool hud=hudRequested&&std::string(hudRequested)=="1";
        AvZNext::Detail::scriptHudEnabled=hud;
        if(!hooks&&!AvZNext::Detail::stateHooks().empty())
            throw std::runtime_error("state hooks require the host --fight-hooks option");
        if(const char* v=std::getenv("PVZ_AVZ2_WORKER_HOOKS");v&&std::string_view(v)=="1")AvZNext::Detail::workerHooksEnabled=true;
        if(const char* v=std::getenv("PVZ_AVZ2_NOTICES");v&&std::string_view(v)=="1")AvZNext::Detail::scriptNoticesEnabled=true;
        if(const char* v=std::getenv("PVZ_AVZ2_MENU_RETURN");v&&std::string_view(v)=="1")AvZNext::Detail::menuReturnEnabled=true;
        if(const char* v=std::getenv("PVZ_AVZ2_MENU_START");v){std::istringstream in(v);int mode;std::string extra;if(!(in>>mode)||in>>extra||mode<0||mode>15)throw std::logic_error("invalid menu start mode");AvZNext::Detail::menuStartMode=mode;}
        if(activeScript&&AvZNext::Detail::workerHooksEnabled)throw std::logic_error("worker hook requires startup registration");
        if(first)AvZNext::Detail::dispatchWorkerHooks();
        auto startScript=[hooks]{
            AvZNext::Detail::dispatchHooks(AvZNext::Detail::HookEvent::BeforeScript);
            AScript();
            if(!hooks&&!AvZNext::Detail::stateHooks().empty())
                throw std::runtime_error("state hooks require the host --fight-hooks option");
            AvZNext::Detail::dispatchHooks(AvZNext::Detail::HookEvent::AfterScript);
            AvZNext::Detail::hookRegistrationClosed=true;
        };
        auto& r=AvZNext::Detail::r();
        if(const char* pace=std::getenv("PVZ_AVZ2_SCRIPT_PACE");pace&&std::string_view(pace)=="1")r.scriptPaceEnabled=true;
        r.plantEffectsEnabled=plantEffectProfile();r.cardProofEnabled=cardProofProfile();
        if(const char* v=std::getenv("PVZ_AVZ2_CONFIRMED_CARD");v&&std::string_view(v)=="1")r.confirmedCardEnabled=true;
        if(const char* v=std::getenv("PVZ_AVZ2_HELD_REMOVAL");v&&std::string_view(v)=="1")r.heldRemovalEnabled=true;
        if(r.heldRemovalEnabled&&(!privateAvzProfile()||r.confirmedCardEnabled||r.cardProofEnabled||r.plantEffectsEnabled))
            throw std::logic_error("held removal requires explicit private profile without other sync card/effect proofs");
        if(r.confirmedCardEnabled&&(r.cardProofEnabled||r.plantEffectsEnabled))throw std::logic_error("incompatible confirmed-card profile");
        if(const char* keys=std::getenv("PVZ_AVZ2_BOARD_KEYS");keys&&std::string(keys)=="1")r.boardKeysEnabled=true;
        if(const char* held=std::getenv("PVZ_AVZ2_BOARD_KEY_PRESS");held&&std::string(held)=="1"){if(!r.boardKeysEnabled)throw std::logic_error("key press requires board keys");r.keyPressEnabled=true;}
        if(const char* mouse=std::getenv("PVZ_AVZ2_BOARD_MOUSE");mouse&&std::string(mouse)=="1"){if(!r.boardKeysEnabled)throw std::logic_error("mouse requires board keys");r.boardMouseEnabled=true;}
        if(const char* key=std::getenv("PVZ_AVZ2_RELOAD_CANCEL_KEY");key){
            std::istringstream in(key);int code;std::string extra;
            if(!(in>>code)||in>>extra||!reload||!r.boardKeysEnabled||activeScript||
               !((code>=48&&code<=57)||(code>=65&&code<=90)))throw std::logic_error("invalid host reload cancellation profile");
            r.reloadCancelExpected=code;
        }
        if(const char* d=std::getenv("PVZ_AVZ2_COLLECT_ORDINARY");d&&std::string_view(d)=="1")r.collectorMask=63|(1<<16)|(1<<22);
        if(activeScript)r.firstActiveScript=startScript;
        else startScript();
        if(r.reloadCancelExpected!=r.reloadCancelKey)throw std::logic_error("script did not declare approved reload cancellation key");
        r.started=true;
        const char* requested=std::getenv("PVZ_AVZ2_PLACE_ITEMS");
        const char* seedCD=std::getenv("PVZ_AVZ2_SEED_CD");
        // Legacy hosts never request the extension. New hosts can negotiate
        // it without changing exact legacy recorded frames.
        const char* zombieDetail=std::getenv("PVZ_AVZ2_ZOMBIE_DETAIL");
        const bool seed=seedCD&&std::string(seedCD)=="1",zombie=zombieDetail&&std::string(zombieDetail)=="1";
        // READY1–5 retain independent legacy contracts. Combined fields are
        // negotiated explicitly, with a distinct startup-roster variant.
        const char* gridRequested=std::getenv("PVZ_AVZ2_GRID_COOLDOWN");
        const bool grid=gridRequested&&std::string(gridRequested)=="1";
        const char* stateRequested=std::getenv("PVZ_AVZ2_ZSTATE");
        const bool state=stateRequested&&std::string(stateRequested)=="1";
        const char* geomRequested=std::getenv("PVZ_AVZ2_ZOMBIE_GEOMETRY"),*rejectRequested=std::getenv("PVZ_AVZ2_PLANT_REJECT");
        const bool geom=geomRequested&&std::string(geomRequested)=="1",reject=rejectRequested&&std::string(rejectRequested)=="1";
        const char* healthRequested=std::getenv("PVZ_AVZ2_ENTITY_HEALTH");
        const bool health=healthRequested&&std::string(healthRequested)=="1";
        const int extCount=int(grid)+int(state)+int(geom)+int(reject)+int(health);
        const int version=health?(chooser?19:roster?18:extCount>1?17:16):
            extCount&&(extCount>1||chooser||roster)?(chooser?15:roster?14:13):
            reject?9:state?10:geom?11:grid?12:chooser?8:roster?(seed&&zombie?7:5):seed&&zombie?6:seed?3:zombie?4:
            requested&&std::string(requested)=="1"?2:1;
        std::cout<<"READY "<<version<<'\n';
        if(chooser){
            auto& deck=AvZNext::Detail::deckIntent;
            if(!deck)std::cout<<"DECK 0\n";
            else{
                std::cout<<"DECK "<<deck->seeds.size()<<' '<<deck->interval;
                for(int c:deck->seeds)std::cout<<' '<<c;
                std::cout<<'\n';
            }
        }
        if(AvZNext::Detail::deckFillEnabled)std::cout<<"DECKFILL 1\n";
        if(legacyExact){
            const auto& base=AvZNext::Detail::liveExactBase;
            const auto& waves=AvZNext::Detail::liveExactWaves;
            if(!base&&waves.empty())std::cout<<"LEGACYEXACT 0\n";
            else{
#ifdef PVZNEXT_AVZ2_LIVE_EXACT_ROSTER_PORT
                std::cout<<"V2EXACT 1 "<<(base?base->size():0);
#else
                if(!base)throw std::logic_error("legacy exact declaration missing base");
                std::cout<<"LEGACYEXACT 1 "<<static_cast<int>(AvZNext::Detail::exactPreserveFlagBungees)<<' '<<base->size();
#endif
                if(base)for(int t:*base)std::cout<<' '<<t;
                std::cout<<' '<<waves.size();
                for(const auto& [w,raw]:waves){std::cout<<' '<<w<<' '<<raw.size();for(int t:raw)std::cout<<' '<<t;}
                std::cout<<'\n';
            }
        }
        if(natural){
            auto& declared=AvZNext::Detail::naturalRosterIntent;
            if(!declared)throw std::runtime_error("explicit natural-roster port requested but script did not declare ASetZombies");
            std::cout<<"NATURAL "<<declared->types.size()<<' '<<declared->mode;
            for(int type:declared->types)std::cout<<' '<<type;
            std::cout<<'\n';
        }
        if(const char* pg=std::getenv("PVZ_AVZ2_PLANT_GEOMETRY");pg&&std::string(pg)=="1")std::cout<<"PGEOM 1\n";
        if(const char* pp=std::getenv("PVZ_AVZ2_PLANT_POSITION");pp&&std::string(pp)=="1")std::cout<<"PPOS 1\n";
        if(const char* gc=std::getenv("PVZ_AVZ2_GRID_CENTERS");gc&&std::string(gc)=="1")std::cout<<"GCENTERS 1\n";
        if(const char* d=std::getenv("PVZ_AVZ2_VISIBLE_ITEMS");d&&std::string_view(d)=="1")std::cout<<"DROPS 1\n";
        if(originalLawnProfile()){
            const char* gc=std::getenv("PVZ_AVZ2_GRID_CENTERS");
            require(gc&&std::string_view(gc)=="1");std::cout<<"ORIGINALCOORDS 1\n";
        }
        if(originalHudProfile()){require(originalLawnProfile()&&hud);std::cout<<"ORIGINALHUD 1\n";}
        if(hud)std::cout<<"HUD 1\n";
        if(hooks)std::cout<<"HOOKS 1\n";
        if(reload)std::cout<<"RELOAD "<<static_cast<int>(AvZNext::Detail::reloadIntent)<<'\n';
        if(activeScript)std::cout<<"ACTIVE 1\n";
        if(const char* cobs=std::getenv("PVZ_AVZ2_COBS");cobs&&std::string(cobs)=="1")std::cout<<"COBS 1\n";
        if(cobStateProfile())std::cout<<"COBSTATE 1\n";
        if(cobCountdownProfile())std::cout<<"COBCOUNT 1\n";
        if(const char* cobsCd=std::getenv("PVZ_AVZ2_COB_CD");cobsCd&&std::string(cobsCd)=="1")std::cout<<"COBCD 1\n";
        if(const char* repair=std::getenv("PVZ_AVZ2_COB_REPAIR");repair&&std::string(repair)=="1")std::cout<<"COBREPAIR 1\n";
        if(separateSeedCost())std::cout<<"SEEDCOST 1\n";
        if(seedBaseProfile())std::cout<<"SEEDBASE 1\n";
        if(r.scriptPaceEnabled){std::cout<<"PACE_INIT "<<r.paceMilli<<'\n';r.paceDirty=false;}
        if(r.plantEffectsEnabled)std::cout<<"PLANTEFFECTS 1\n";
        if(r.boardKeysEnabled){std::cout<<"KEYTRIG "<<r.subscribedBoardKeys.size();for(int k:r.subscribedBoardKeys)std::cout<<' '<<k;std::cout<<'\n';}
        if(r.keyPressEnabled){std::cout<<"HELDKEYS "<<r.heldBoardKeys.size();for(int k:r.heldBoardKeys)std::cout<<' '<<k;std::cout<<'\n';}
        if(r.reloadCancelKey>=0)std::cout<<"RELOADCANCELKEY "<<r.reloadCancelKey<<'\n';
        if(const char* logs=std::getenv("PVZ_AVZ2_LOG_DIR");logs&&*logs)std::cout<<"FILELOGS 1\n";
        if(survivalRoundProfile())std::cout<<"SURVROUND 1\n";
        if(privateAvzProfile())std::cout<<"PRIVATEAVZ 1\n";
        if(const char* history=std::getenv("PVZ_AVZ2_PRIVATE_HISTORY");history&&std::string_view(history)=="1")std::cout<<"PRIVATEHISTORY 1\n";
        if(const char* maid=std::getenv("PVZ_AVZ2_PRIVATE_MAID");maid&&std::string_view(maid)=="1")std::cout<<"PRIVATEMAID 1\n";
        if(privateEntityProfile())std::cout<<"PRIVATEENTITIES 1\n";
        if(originalFullGridProfile()){require(privateAvzProfile()&&originalLawnProfile());std::cout<<"ORIGINALFULLGRID 1\n";}
        if(originalFullZombieProfile()){require(privateAvzProfile()&&privateEntityProfile()&&originalLawnProfile());std::cout<<"ORIGINALFULLZOMBIES 1\n";}
        if(originalPlantLookupProfile()){require(privateAvzProfile()&&privateEntityProfile()&&originalLawnProfile());std::cout<<"ORIGINALPLANTLOOKUP 1\n";}
        if(originalFullPlantsProfile()){require(originalPlantLookupProfile()&&privateAvzProfile()&&privateEntityProfile()&&originalLawnProfile());std::cout<<"ORIGINALFULLPLANTS 1\n";}
        if(originalZombieExtrasProfile()){require(originalFullZombieProfile()&&privateAvzProfile()&&privateEntityProfile()&&originalLawnProfile());std::cout<<"ORIGINALZOMBIEEXTRAS 1\n";}
        if(privateScenarioProfile()){
            if(!AvZNext::Detail::privateScopedModsIntent)throw std::logic_error("private scenario startup must declare scoped modifiers");
            std::cout<<"PRIVATEMODS "<<*AvZNext::Detail::privateScopedModsIntent<<'\n';
        }
        if(privateRosterProfile()){
            const auto& rosterState=AvZNext::Detail::privateRosterState;
            if(!rosterState||rosterState->rosterDeclared!=!rosterState->configuredTypes.empty()||rosterState->limitsDeclared!=!rosterState->limits.empty())
                throw std::logic_error("script did not confirm actual private roster/limits declaration");
            std::cout<<"PRIVATEROACK "<<static_cast<int>(rosterState->rosterDeclared)<<' '<<static_cast<int>(rosterState->limitsDeclared)<<'\n';
        }
        if(privateExactRosterProfile()){
            auto& base=AvZNext::Detail::exactBaseIntent;auto& waves=AvZNext::Detail::exactWaveIntent;
            if(!base)throw std::logic_error("private exact roster declaration missing");
            std::cout<<"PRIVATEEXACT "<<static_cast<int>(AvZNext::Detail::exactPreserveFlagBungees)<<' '<<base->size();for(int t:*base)std::cout<<' '<<t;
            std::cout<<' '<<waves.size();for(const auto& [w,list]:waves){std::cout<<' '<<w<<' '<<list.size();for(int t:list)std::cout<<' '<<t;}std::cout<<'\n';
        }
        if(privateWavelengthProfile()){
            auto values=AvZNext::Detail::privateWavelengthIntent;std::sort(values.begin(),values.end());
            if(values.empty())throw std::logic_error("missing script private wavelength declaration");
            std::cout<<"PRIVATEWAVELENGTH "<<values.size();for(auto [wave,length]:values)std::cout<<' '<<wave<<' '<<length;std::cout<<'\n';
        }
        if(AvZNext::Detail::workerHooksEnabled)std::cout<<"WORKERHOOKS 1\n";
        if(AvZNext::Detail::scriptNoticesEnabled)std::cout<<"NOTICES 1\n";
        if(AvZNext::Detail::menuStartMode>=0)std::cout<<"MENUSTART "<<AvZNext::Detail::menuStartMode<<'\n';
        if(AvZNext::Detail::menuReturnEnabled)std::cout<<"MENURETURN 1\n";
        if(cardProofProfile())std::cout<<"CARDPROOF 1\n";
        if(r.confirmedCardEnabled)std::cout<<"CONFIRMEDCARD 1\n";
        if(r.heldRemovalEnabled)std::cout<<"HELDREMOVAL 1\n";
        std::cout<<std::flush;
        std::string head;
        while(std::getline(std::cin,head)){
            if(!head.empty()&&head.back()=='\r')head.pop_back();
            if(head.size()>512)throw std::runtime_error("frame header oversized");
            if(head.starts_with("EXIT ")){
                std::string reason;int count;fields(head,"EXIT",reason,count);
                require(hooks&&count>=0&&count<=256);
                std::vector<AvZNext::Receipt> final;
                for(int i=0;i<count;i++){
                    AvZNext::Receipt a;fields(line(),"R",a.id,a.result,a.observedTick);
                    require(a.id>0&&!a.result.empty()&&a.result.size()<=100&&a.observedTick>=-1);
                    final.push_back(std::move(a));
                }
                if(privateExitProfile()){
                    AvZNext::PrivateTerminalObservation terminal;
                    fields(line(),"PRIVATEEXIT",terminal.boardSession,terminal.epoch,terminal.tick,terminal.round,terminal.wave,terminal.sun,terminal.flagsCompleted,terminal.reason,terminal.scene);
                    require(privateScenarioProfile()&&privateAvzProfile()&&r.current&&terminal.boardSession>0&&terminal.epoch>=r.current->epoch&&terminal.tick>=r.current->tick&&terminal.round>=0&&terminal.wave>=0&&terminal.wave<=20&&terminal.sun>=0&&terminal.flagsCompleted>=0&&terminal.reason==reason&&
                        ((reason=="lost"&&terminal.scene=="ZombiesWon")||(reason=="survival-transition"&&(terminal.scene=="Playing"||terminal.scene=="LevelIntro"))));
                    AvZNext::Detail::terminalObservation=std::move(terminal);
                }
                require(line()=="END");
                r.finishFight(std::move(reason),final);
                std::cout<<"DONE\n"<<std::flush;
                return AvZNext::Detail::observedExitReason=="survival-transition" &&
                       AvZNext::Detail::reloadIntent==AReloadMode::MAIN_UI_OR_FIGHT_UI;
            }
            r.observe(readFrame(head),std::cout);
            if(r.stop&&r.pending.empty()){
                if(!r.effectVerifications.empty())throw std::runtime_error("script stopped before actual plant effect verification");
                if(r.returnToMenuRequested)std::cout<<"MENU_RETURN\n";
                std::cout<<"DONE\n"<<std::flush;return false;
            }
            if(r.scriptPaceEnabled&&r.paceDirty){std::cout<<"PACE "<<r.paceMilli<<'\n';r.paceDirty=false;}
            std::cout<<"END\n"<<std::flush;
        }
        if(!r.pending.empty())throw std::runtime_error("host disconnected before real operation acknowledgements");
        throw std::runtime_error("host disconnected without stop");
}
static void resetRound(){
    using namespace AvZNext::Detail;
    auto& rt=r();
    // finishFight resolved receipts, stopped timers and destroyed coroutines while the old runtime was live.
    require(rt.finishedFight && rt.pending.empty() && rt.connections.empty() && rt.tasks.empty());
    const auto lastId=rt.serial;
    rt=Runtime{}; rt.serial=lastId; // never let a saved request ID alias a new request
    observedExitReason.clear(); terminalObservation.reset(); hookRegistrationClosed=false;
    reloadIntent=AReloadMode::NONE; noticeCount=0;
    previewRoster.reset(); startupFieldScene.reset(); startupFieldContext.reset(); deckIntent.reset(); naturalRosterIntent.reset();
    liveExactBase.reset(); liveExactWaves.clear(); exactPreserveFlagBungees=false;
    repairStatuses.clear(); aCobManager=ACobManager{}; aPainter=APainter{};
    aIceFiller.ResetRoundState(); aPlantFixer.ResetRoundState();
    if(resetLegacyDefaults)resetLegacyDefaults();
    // stateHooks(), workerHooks() belong to living C++ objects, not the finished board frame.
}
int main(){
    std::ios::sync_with_stdio(false); std::cin.tie(nullptr);
    try{
        const char* opt=std::getenv("PVZ_AVZ2_PERSIST_ROUNDS");
        if(!opt || std::string_view(opt)!="1"){(void)runRound(true);return 0;}
        std::cout<<"ROUNDSESSION 1\n"<<std::flush;
        bool nextAllowed=true;
        for(int i=1;;++i){
            const auto control=line();
            if(control=="CLOSE"){std::cout<<"CLOSED\n"<<std::flush;return 0;}
            int requested=0;fields(control,"BEGIN",requested);
            require(nextAllowed && requested==i && i<=20);
            if(i>1)resetRound();
            nextAllowed=runRound(i==1);
        }
    }catch(const std::exception& e){
        std::cerr<<"AvZ2 SDK rejected session: "<<e.what()<<'\n';return 2;
    }catch(...){
        std::cerr<<"AvZ2 SDK rejected session: callback exception\n";return 2;
    }
}
