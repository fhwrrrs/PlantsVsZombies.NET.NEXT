#include <avz.h>
#include <cstdlib>
#include <iostream>
void AScript(){
    AConnect([]{return true;},[]{
        if(const char* v=std::getenv("CONFIRMED_QA_PREFIX");v&&std::string_view(v)=="1")
            AvZNext::ScheduleCard(ATime(1,20),ASUNFLOWER,1,2);
        const bool result=AvZNext::ConfirmedCard(ASUNFLOWER,1,1);
        std::cerr<<"UNEXPECTED CONFIRMED RESPONSE "<<result<<'\n';
        AvZNext::RequestStop();
    });
}
