// Independent synthetic lifecycle worker. Fixed known fixture profiles only.
// The next process must receive state explicitly; no implicit OS/file state.
#include <charconv>
#include <cstdint>
#include <iostream>
#include <string>
#include <string_view>
#include <vector>
#include <limits>
#include <algorithm>
int main(){
    std::string line;
    if(!std::getline(std::cin,line)||line.size()>128)return 1;
    std::vector<int> v;
    std::string_view rest=line;
    while(!rest.empty()){
        auto stop=rest.find(' ');auto f=rest.substr(0,stop);int n{};
        auto [end,ec]=std::from_chars(f.data(),f.data()+f.size(),n);
        if(ec!=std::errc{}||end!=f.data()+f.size())return 2;
        v.push_back(n);if(stop==std::string_view::npos)break;rest.remove_prefix(stop+1);
    }
    // input group, worker, synthetic outcome 0=intro/1=loss, scalar fields
    if(v.size()<6||v[0]<0||v[0]>4||v[1]<1||v[2]<0||v[2]>1)return 3;
    const int group=v[0],worker=v[1],outcome=v[2];
    constexpr int arity[]={3,6,3,5,6};
    if(v.size()!=std::size_t(3+arity[group]))return 4;
    std::vector<int> state(v.begin()+3,v.end());
    auto emit=[&](std::string_view stage){
        std::cout<<"RINGSTATE "<<worker<<' '<<stage;
        for(int x:state)std::cout<<' '<<x;
        std::cout<<'\n';
    };
    emit("IMPORT");
    if(state[0]>std::numeric_limits<int>::max()-2)return 5;
    state[0]+=2;
    if(group==1){state[5]=0;if(state[0]>240000){state[0]=0;state[2]=1;}}
    if(group==3){state[3]=1;state[4]=0;}
    if(group==4){state[2]=0;state[3]=1;state[4]=0;state[5]=0;}
    emit("ENTER");
    // Own synthetic exercise: persist a counter and a strategy scalar from
    // an invented callback event. The original gameplay strategy is not run.
    if(state[1]==std::numeric_limits<int>::max())return 6;
    ++state[1];
    if(group==0)state[2]=0;
    if(group==1){state[3]=2;state[4]=6;state[5]=1;}
    if(group==2||group==3)state[2]=outcome;
    emit("PREEXIT");
    bool rewind=(group==2||group==3)?state[2]!=0:outcome!=0&&!(group==1&&state[2]!=0);
    if(rewind){
        if(state[0]<std::numeric_limits<int>::min()+10)return 7;
        state[0]-=10;
        if(group!=2&&group!=3){state[0]=std::max(0,state[0]);if(state[1]==std::numeric_limits<int>::max())return 8;++state[1];}
    }
    if(group==2||group==3)state[2]=0;
    emit("EXIT");
}
