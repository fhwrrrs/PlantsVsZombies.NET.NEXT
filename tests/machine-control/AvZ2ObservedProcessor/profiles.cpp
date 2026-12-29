#include <avz.h>
#include <iostream>
int main(){
    for(int n=0;n<243;n++){
        int v=n;std::array<std::optional<bool>,5> facts;
        for(auto& f:facts){int t=v%3;v/=3;if(t<2)f=bool(t);}
        auto result=AvZNext::ClassifyPublicRoster(facts[0],facts[1],facts[2],facts[3],facts[4]);
        std::cout<<n<<' '<<(result?static_cast<int>(*result):-1)<<'\n';
    }
}
