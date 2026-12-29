#include <avz.h>
void AScript(){
 AConnect([]{return true;},[]{
  const int t=AvZNext::Detail::r().current->tick;
  if(t==100)ACard(ADOOM_SHROOM,1,1);
  if(t==101)AvZNext::CorrectOriginalObservedAshEffect(ADOOM_SHROOM,1,1,100);
  if(t>=205){std::fputs("CORRECT_WIRE_OK\n",stderr);AvZNext::RequestStop();}
 });
}
