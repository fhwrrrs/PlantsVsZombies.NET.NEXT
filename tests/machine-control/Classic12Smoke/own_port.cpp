// Independently authored synthetic test. No external script bytes.
#include <avz.h>
using namespace AvZ;
void Script(){
  SetZombies({TT_4,PJ_0});
  SelectCards({XPG_8,YTZD_2});
  SetTime(-600,1);
  pao_operator.resetPaoList({{1,1},{2,3}});
  SetTime(100,1);
  pao_operator.pao(5,8.25);
  Delay(1);
  pao_operator.recoverPao(4,9);
}
