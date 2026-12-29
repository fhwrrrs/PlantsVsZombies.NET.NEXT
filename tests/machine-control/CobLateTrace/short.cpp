// Locally authored narrow QA projection, not the source of an external script.
#include <avz.h>
using namespace AvZ;
void Script() {
    SetTime(-700,20);
    pao_operator.resetPaoList({{1,5},{2,5},{3,1},{4,1},{3,3},{4,3},{3,5},{4,5},{3,7},{4,7},{5,5},{6,5}});
    SetTime(-650,20);
    item_collector.stop();
    SetTime(-450,20);
    item_collector.start();
    SetTime(-150,20);
    pao_operator.pao(4,7);
    SetTime(-95,20);
    pao_operator.pao({{2,9},{5,9}});
    SetTime(278,20);
    pao_operator.recoverPao({{2,9},{5,9},{2,9},{5,9}});
}
