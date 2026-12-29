#include <avz.h>
#include <cassert>
#include <limits>
#include <sstream>
using namespace AvZ;
PaoOperator aux;
int main() {
    SetTime(8,1);Card(WDSS_0,3,2);SetTime(11);Delay(-2);
    Card(1,3,3);Card({{M_HBG_14,3,4},{YTZD_2,3,5}});
    std::ostringstream o,e;
    assert(Next::write(o,e));assert(o.str()=="NEXT-AVZ-PLAN 1\n1 8 0 3 2\n1 9 101 3 3\n1 9 62 3 4\n1 9 2 3 5\n");
    Next::plan={};o.str("");e.str("");
    SelectCards({WDSS_0,HBG_14,M_HBG_14,KFD_35});
    SetTime(-599,1);pao_operator.resetPaoList({{1,1},{2,1}});aux.autoGetPaoList();ice_filler.start({{1,6},{2,6}});
    SetTime(-95,2);pao_operator.pao({{2,7.7},{5,8.8}});aux.recoverPao(3,9.5);
    pao_operator.rawPao({{1,1,4,0.5},{2,1,3,8.25}});
    ice_filler.coffee();
    assert(Next::write(o,e));
    assert(o.str()=="NEXT-AVZ-PLAN 2\ndeck 0 14 62 35\nop 1 -599 list 1 1 1 2 1\nop 1 -599 auto 2\nop 1 -599 ice 1 6 2 6\nop 2 -95 fire 1 2 770\nop 2 -95 fire 1 5 880\nop 2 -95 recover 2 3 950\nop 2 -95 rawcob 1 1 4 50\nop 2 -95 rawcob 2 1 3 825\nop 2 -95 coffee\n");
    o.str("");SetZombies({PJ_0});OpenMultipleEffective();ice3(298);
    assert(!Next::write(o,e)&&o.str().empty());
    assert(e.str().find("research-only")!=std::string::npos && e.str().find("ice3-timing")!=std::string::npos);
    assert(e.str().find("repeat-across-rounds")==std::string::npos && e.str().find("recognized: fire (2 operations)")!=std::string::npos);
    Next::plan={};o.str("");e.str("");OpenMultipleEffective();Card(WDSS_0,1,1);assert(Next::write(o,e));
    assert(o.str()=="NEXT-AVZ-PLAN 3\nrepeat main\nop 1 0 card 0 1 1\n");
    Next::plan={};o.str("");e.str("");OpenMultipleEffective('C',MAIN_UI_OR_FIGHT_UI);Card(WDSS_0,1,1);assert(Next::write(o,e));
    assert(o.str()=="NEXT-AVZ-PLAN 3\nrepeat survival\nop 1 0 card 0 1 1\n");
    Next::plan={};o.str("");e.str("");OpenMultipleEffective('Q',MAIN_UI_OR_FIGHT_UI);Card(WDSS_0,1,1);assert(!Next::write(o,e));
    assert(o.str().empty()&&e.str().find("unsupported-repeat-options")!=std::string::npos);
    Next::plan={};o.str("");e.str("");SetTime(-95,1);Card(WDSS_0,1,1);assert(Next::write(o,e));
    assert(o.str()=="NEXT-AVZ-PLAN 2\nop 1 -95 card 0 1 1\n");
    Next::plan={};o.str("");e.str("");Delay(1);assert(!Next::write(o,e));
    Next::plan={};o.str("");e.str("");SetTime(INT_MAX,1);Delay(1);assert(!Next::write(o,e));
    Next::plan={};o.str("");e.str("");pao_operator.pao(2,8.251);assert(!Next::write(o,e));
    Next::plan={};o.str("");e.str("");pao_operator.pao(2,std::numeric_limits<double>::quiet_NaN());assert(!Next::write(o,e));
    Next::plan={};o.str("");e.str("");pao_operator.resetPaoList({{1,1},{1,1}});assert(!Next::write(o,e));
    Next::plan={};o.str("");e.str("");SelectCards({M_PEASHOOTER,M_HBG_14});assert(!Next::write(o,e));
    Next::plan={};o.str("");e.str("");
    const std::vector<PlantType> deck={WDSS_0,M_HBG_14};
    const std::vector<Grid> cells={{1,1},{1,2}};
    const std::vector<Position> targets={{2,7.7f},{4,8.8f}};
    SelectCards(deck);SetTime(-599,1);pao_operator.resetPaoList(cells);ice_filler.start(cells);
    SetTime(-95,1);pao_operator.pao(targets);pao_operator.recoverPao(std::vector<Position>{{2,7.8f}});
    assert(Next::write(o,e));assert(o.str().find("deck 0 62\n")!=std::string::npos);
    assert(o.str().find("fire 1 2 770\n")!=std::string::npos && o.str().find("fire 1 4 880\n")!=std::string::npos);
    assert(o.str().find("recover 1 2 780\n")!=std::string::npos);
    Next::plan={};o.str("");e.str("");pao_operator.pao(2,8.251f);assert(!Next::write(o,e));
    Next::plan={};o.str("");e.str("");Card(WDSS_0,cells);assert(Next::write(o,e));
    assert(o.str()=="NEXT-AVZ-PLAN 2\nop 1 0 cardany 0 1 1 1 2\n");
    Next::plan={};o.str("");e.str("");Card(1,{{1,1},{1,1}});assert(!Next::write(o,e));
    Next::plan={};o.str("");e.str("");for(int i=0;i<257;i++)Card(WDSS_0,1,1);assert(!Next::write(o,e));
    std::cout<<"PASS C++ phase1 and phase2 encoding, negative leads, separate lists, fractional raw and recovery targets, deck/ice configuration, and fail-closed bounds\n";
}
