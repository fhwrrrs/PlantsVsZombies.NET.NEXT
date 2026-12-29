// Own bounded process-boundary fixture only, never original code or game I/O.
#include <array>
#include <charconv>
#include <iostream>
#include <string>
#include <string_view>
#include <vector>
#include <cstdint>
#include <limits>
int main() {
    std::string line;
    if(!std::getline(std::cin,line)||line.size()>256) return 2;
    std::vector<std::string_view> fields;
    std::string_view rest=line;
    while(!rest.empty()) {
        auto pos=rest.find(' ');
        fields.emplace_back(rest.substr(0,pos));
        if(pos==std::string_view::npos) break;
        rest.remove_prefix(pos+1);
    }
    if(fields.size()<4||fields[0]!="RINGSTATE"||fields.size()>10) return 3;
    if(fields[2]!="IMPORT" && fields[2]!="ENTER" && fields[2]!="PREEXIT" && fields[2]!="EXIT")return 4;
    for(std::size_t i=3;i<fields.size();++i) {
        std::int32_t value{};
        auto f=fields[i];
        auto [end,ec]=std::from_chars(f.data(),f.data()+f.size(),value);
        if(ec!=std::errc{}||end!=f.data()+f.size()) return 5;
        if(i==3) std::cout<<"KEY "<<value%10<<'\n';
    }
    std::cout<<line<<'\n';
}
