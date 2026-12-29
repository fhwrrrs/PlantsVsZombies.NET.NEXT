#include <avz.h>
using namespace AvZ;
void Script(){
    SetTime(30,1);
    Card(PEASHOOTER,{{3,4},{1,5}});
    Delay(10);
    Card(1,std::vector<Grid>{{2,9},{1,6}});
}
