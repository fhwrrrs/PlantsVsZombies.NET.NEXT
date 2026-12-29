// Authored actual normal-game QA, not external original script.
#include <avz.h>
#include <cassert>
#include <iostream>
static int startup=0;
AOnAfterInject(AEnterGame(AAsm::SURVIVAL_ENDLESS_STAGE_3);++startup;AMsgBox::Show("worker startup, no injection"));
void AScript(){
    assert(startup==1);
    ASelectCards({ASUNFLOWER,APEASHOOTER,ALILY_PAD,AWALL_NUT,APOTATO_MINE,ACHERRY_BOMB,ASQUASH,ATANGLE_KELP,ATALL_NUT,ABLOVER},1);
    AConnect([]{return true;},[id=0LL,bad=0LL,shovel=0LL,identity=-1]()mutable{
        if(!id){
            assert(!AvZNext::ObservedCardPlant(12345));
            id=AvZNext::RequestObservedCard(ASUNFLOWER,1,2);
            bad=AvZNext::RequestObservedCard(ASUNFLOWER,1,2);
            assert(!AvZNext::Ack(id)&&!AvZNext::ObservedCardPlant(id));
            return;
        }
        if(!shovel&&AvZNext::Ack(id)&&AvZNext::Ack(bad)){
            auto ack=AvZNext::Ack(id);auto p=AvZNext::ObservedCardPlant(id);
            assert(ack->result=="planted"&&p&&p->Row()==0&&p->Col()==1&&p->Type()==ASUNFLOWER);
            assert(AvZNext::Ack(bad)->result!="planted"&&!AvZNext::ObservedCardPlant(bad));
            identity=p->Id();std::cerr<<"MENUQA proven new plant id "<<identity<<" ack "<<ack->observedTick<<" observed "<<AGetMainObject()->GameClock()<<'\n';
            AShovel(1,2);shovel=AvZNext::LastRequestId();return;
        }
        if(shovel&&AvZNext::Ack(shovel)){
            assert(AvZNext::Ack(shovel)->result=="shoveled"&&!AvZNext::ObservedCardPlant(id)&&identity>=0);
            AMsgBox::Show("native receipt verified; requesting save-preserving menu");
            ABackToMain();
        }
    });
}
