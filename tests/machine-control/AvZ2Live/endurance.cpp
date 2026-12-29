// Self-written ordinary night-fog survival strategy, NOT the referenced FE
// intelligent-cobless or Python snake scripts. Starts from native empty board.
// Use only observed own plants, available cards/cooldowns and finite sun.
// No zombie queries, no clock/roster/health/speed changes, no hidden positions.
#include <avz.h>
#include <array>
#include <cassert>
#include <iostream>

#ifndef QA_TARGET_WAVE
#define QA_TARGET_WAVE 3
#endif
#ifndef QA_TAIL_TICKS
#define QA_TAIL_TICKS 500
#endif
#ifndef QA_UNTIL_TERMINAL
#define QA_UNTIL_TERMINAL 0
#endif

namespace {
constexpr std::array<int,6> lanes={1,2,5,6,3,4};
constexpr std::array<int,7> grassCols={6,5,4,7,3,2,1};
std::array<int,54> retryAfter{};
bool registrationReturned=false;
long long outstanding=0;
int issued=0, success=0, rejects=0, nextLane=0;
int lastWave=-1, lastRow=0,lastCol=0,lastType=-1;
int key(int row,int col){return (row-1)*9+col-1;}
bool free_cell(int row,int col,int now)
{
    return retryAfter[key(row,col)]<=now && AGetPlantIndex(row,col)<0;
}
void plant(APlantType seed,int row,int col,int now)
{
    assert(!outstanding && AvZNext::Pending()==0);
    ACard(seed,row,col);
    outstanding=AvZNext::LastRequestId();
    assert(outstanding>0);
    ++issued;lastRow=row;lastCol=col;lastType=seed;
    std::cerr<<"AVZ2END request "<<outstanding<<" tick "<<now<<" seed "<<lastType
             <<" row "<<row<<" col "<<col<<" sun "<<AGetMainObject()->Sun()<<'\n';
}
void step()
{
    assert(registrationReturned && AvZNext::Hidden());
    const int now=AGetMainObject()->GameClock(), wave=ANowWave();
    if(wave!=lastWave)
    {
        lastWave=wave;
        std::cerr<<"AVZ2END wave "<<wave<<" tick "<<now<<" sun "<<AGetMainObject()->Sun()
                 <<" restored "<<success<<" rejected "<<rejects<<'\n';
    }
    if(outstanding)
    {
        const auto* a=AvZNext::Ack(outstanding);
        if(!a) return;
        if(a->result=="planted")++success;
        else
        {
            ++rejects;
            // A blocked ordinary input never grants permission to bypass it.
            // Re-observe and back off this cell for one game second.
            retryAfter[key(lastRow,lastCol)]=now+100;
        }
        std::cerr<<"AVZ2END ack "<<outstanding<<" "<<a->result<<" observed "<<a->observedTick<<'\n';
        outstanding=0;
    }
    if(!QA_UNTIL_TERMINAL && (wave>QA_TARGET_WAVE ||
       (wave==QA_TARGET_WAVE && ANowTime(QA_TARGET_WAVE)>=QA_TAIL_TICKS)))
    {
        assert(AvZNext::Pending()==0);
        std::cerr<<"AVZ2END stop wave "<<wave<<" tick "<<now<<" success "<<success
                 <<" rejected "<<rejects<<" issued "<<issued<<" sun "<<AGetMainObject()->Sun()<<'\n';
        AvZNext::RequestStop();
        return;
    }
    // Two native water cells consume at most the initial fifty sun. Never
    // pretend to collect a dropped sun or create a lily for an unavailable card.
    if(AIsSeedUsable(ALILY_PAD) && AGetMainObject()->Sun()>=25)
        for(int row:{3,4})
            if(free_cell(row,5,now)){plant(ALILY_PAD,row,5,now);return;}

    if(!AIsSeedUsable(APUFF_SHROOM)) return; // ordinary cooldown, not fake wait/tick advance
    // Round-robin all six lanes; in water use the observed lily, never plant
    // onto bare water. Replant visible gaps and build backup grass rows as
    // free Puff-shroom cooldowns permit. No inference about hidden enemy rows.
    for(int j=0;j<6;++j)
    {
        int index=(nextLane+j)%6,row=lanes[index];
        if(row==3||row==4)
        {
            if(retryAfter[key(row,5)]>now || AGetPlantIndex(row,5,ALILY_PAD)<0 ||
               AGetPlantIndex(row,5,APUFF_SHROOM)>=0)continue;
            nextLane=(index+1)%6;plant(APUFF_SHROOM,row,5,now);return;
        }
        for(int col:grassCols)
            if(free_cell(row,col,now))
            {
                nextLane=(index+1)%6;plant(APUFF_SHROOM,row,col,now);return;
            }
    }
}
}

void AScript()
{
    AConnect([]{assert(registrationReturned);return true;},[]{step();});
    registrationReturned=true;
}
