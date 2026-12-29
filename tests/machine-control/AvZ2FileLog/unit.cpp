#include <avz.h>
#include <cassert>
#include <filesystem>
#include <fstream>
int main(int argc,char** argv){
    assert(argc==2);std::string mode=argv[1];
    if(mode=="disabled"){
        ALogger<AFile> file("timer.txt");
        bool denied=false;try{file.Info("must not write");}catch(const std::logic_error&){denied=true;}assert(denied);
        return 0;
    }
    if(mode=="safe"){
        ALogger<AFile> file("timer.txt");
        file.Info("wave #, grid #",2,AGrid{3,4});
        std::tm stamp{};stamp.tm_year=126;stamp.tm_mon=11;stamp.tm_mday=27;stamp.tm_hour=3;stamp.tm_min=25;
        file.Info("#",std::put_time(&stamp,"%Y/%m/%d %H:%M"));
        file.SetLevel({ALogLevel::ERROR});
        file.Debug("not logged");
        file.Error("bad {}",42);
        file.Error("newline\nterminal\x1b");
        // Duplicate filename cannot overwrite previously created log.
        bool denied=false;try{ALogger<AFile> duplicate("timer.txt");duplicate.Info("overwrite");}catch(const std::runtime_error&){denied=true;}assert(denied);
        for(auto name:{"../outside.txt","dir/file.txt","C:outside.txt",".hidden.log","NUL.txt","a..log","bad.exe"}){denied=false;try{ALogger<AFile> invalid(name);invalid.Info("unsafe");}catch(const std::invalid_argument&){denied=true;}assert(denied);}
        ALogger<AFile> symlink("link.txt");
        denied=false;try{symlink.Info("overwrite target");}catch(const std::runtime_error&){denied=true;}assert(denied);
        ALogger<AConsole> console;console.Info("console unchanged");
        return 0;
    }
    if(mode=="count"){
        for(int i=0;i<8;i++){ALogger<AFile> file("log"+std::to_string(i)+".log");file.Info("line #",i);}
        bool denied=false;try{ALogger<AFile> extra("extra.log");extra.Info("over budget");}catch(const std::runtime_error&){denied=true;}assert(denied);
        return 0;
    }
    if(mode=="budget"){
        ALogger<AFile> first("large.txt"),second("second.txt");
        for(int i=0;i<2000;i++){auto& sink=i%2?first:second;sink.Info(std::string(510,'a'));}
        return 0;
    }
    assert(false);
}
