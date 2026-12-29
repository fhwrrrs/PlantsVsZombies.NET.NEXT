#include <avz.h>
#include <cassert>
void AScript(){
 ASetGameSpeed(1.f);ASkipTick(1,-2);
 AConnect([]{return true;},[]{
  int t=AGetMainObject()->GameClock();
  if(t==12){assert(!AvZNext::Detail::r().skipPaceActive&&AvZNext::Detail::r().paceMilli==1000);AvZNext::RequestStop();}
 });
}
