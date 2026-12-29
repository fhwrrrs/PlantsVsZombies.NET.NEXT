#include <dsl/shorthand.h>
#include <cassert>
int main(){
 assert(A(1,1).Entries().front().offset==-99);
 assert(J(1,1).Entries().front().offset==-99);
 assert(W(1,1).Entries().front().offset==-182);
#ifndef PVZ_NEXT_NATIVE_MUSHROOM_TIMING
 bool required=false;try{(void)I(1,1);}catch(const std::logic_error&){required=true;}assert(required);
#else
 assert(I(1,1,false).Entries().front().offset==-299);
 assert(I(1,1,true).Entries().front().offset==-618);
 assert(N({{1,2},{2,1}}).Entries().front().offset==-299);
 assert(I().Entries().front().offset==-298);
 bool invalid=false;try{(void)N({{1,1},{1,1}});}catch(const std::invalid_argument&){invalid=true;}assert(invalid);
 ATimeline t;
 {AIceFiller f;t=I(f);assert(!f.Lifetime().expired());}
 bool gone=false;try{t.Entries().front().action();}catch(const std::logic_error&){gone=true;}assert(gone);
#endif
}
