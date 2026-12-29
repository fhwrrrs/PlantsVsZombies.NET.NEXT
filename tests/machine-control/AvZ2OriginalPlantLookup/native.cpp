#include <avz.h>
#include <cassert>
#include <cstdlib>
void AScript(){
    AConnect([]{return true;},[step=0,request=0LL,baseId=-1,peaId=-1,iceId=-1]()mutable{
        const bool original=std::getenv("QA_ORIGINAL_PLANT_LOOKUP")!=nullptr;
        assert(AvZNext::OriginalPlantLookupActive()==original);
        auto main=AGetMainObject();
        if(main->PlantArray().Count()<10)return;
        auto requireType=[](int r,int c,int t){auto p=AGetPlantPtr(r,c,t);assert(p);return p->Id();};
        auto wildcard=[&](int r,int c,int expected){const auto p=AGetPlantPtr(r,c);assert(expected==-1?!p:(p&&p->Type()==expected));};
        auto accepted=[&](std::string_view status){const auto* a=AvZNext::Ack(request);if(!a)return false;assert(a->result==status);return true;};
        switch(step){
        case 0:{
            baseId=requireType(3,6,ALILY_PAD);peaId=requireType(3,6,APEASHOOTER);iceId=requireType(2,1,AICE_SHROOM);
            assert(AGetPlantPtr(2,1,AICE_SHROOM)->IsSleeping());
            assert(AGetPlantPtr(2,4,APEASHOOTER)&&AGetPlantPtr(2,4,APUMPKIN));
            wildcard(3,6,original?APEASHOOTER:ALILY_PAD);
            assert(AGetPlantIndex(3,6,AWALL_NUT)==(original?-2:-1));
            auto batch=AGetPlantIndices({{3,6},{2,4},{3,5},{3,6}},AWALL_NUT);
            assert((batch==std::vector<int>{original?-2:-1,original?-2:-1,-1,original?-2:-1}));
            std::cerr<<"PLANTLOOKUPQA initial "<<main->GameClock()<<" lily="<<baseId<<" pea="<<peaId<<" ice="<<iceId<<" wildcard="<<AGetPlantPtr(3,6)->Type()<<'\n';
            request=AvZNext::PriorityShovel(2,4,{APEASHOOTER}).value();step=1;break;}
        case 1:
            if(!accepted("shoveled"))break;
            assert(!AGetPlantPtr(2,4,APEASHOOTER)&&AGetPlantPtr(2,4,APUMPKIN));
            wildcard(2,4,original?-1:APUMPKIN);assert(AGetPlantIndex(2,4,AWALL_NUT)==-1);
            std::cerr<<"PLANTLOOKUPQA pumpkin-only "<<main->GameClock()<<'\n';step=2;[[fallthrough]];
        case 2:
            if(!AIsSeedUsable(APUMPKIN))break;
            ACard(APUMPKIN,3,6);request=AvZNext::LastRequestId();step=3;break;
        case 3:{
            if(!accepted("planted"))break;
            assert(requireType(3,6,ALILY_PAD)==baseId&&requireType(3,6,APEASHOOTER)==peaId);
            int shell=requireType(3,6,APUMPKIN);wildcard(3,6,original?APEASHOOTER:ALILY_PAD);
            assert(AGetPlantIndex(3,6,AWALL_NUT)==(original?-2:-1));
            std::vector<int> idx;AGetPlantIndices({{3,6},{3,6},{2,4}},APUMPKIN,idx);
            auto array=main->PlantArray();assert(idx.size()==3&&idx[0]==idx[1]&&array[idx[0]].Id()==shell);
            std::vector<APlant*> ptr;AGetPlantPtrs({{3,6},{3,6},{2,4}},APUMPKIN,ptr);
            assert(ptr.size()==3&&ptr[0]==ptr[1]&&ptr[0]->Id()==shell&&ptr[2]->Id()==array[idx[2]].Id());
            std::cerr<<"PLANTLOOKUPQA triple "<<main->GameClock()<<" shell="<<shell<<'\n';step=4;[[fallthrough]];}
        case 4:
            if(!AIsSeedUsable(ALILY_PAD))break;
            ACard(ALILY_PAD,3,5);request=AvZNext::LastRequestId();step=5;break;
        case 5:
            if(!accepted("planted"))break;
            assert(AGetPlantPtr(3,5,ALILY_PAD)&&!AGetPlantPtr(3,5,APEASHOOTER));
            wildcard(3,5,original?-1:ALILY_PAD);assert(AGetPlantIndex(3,5,AWALL_NUT)==-1);
            std::cerr<<"PLANTLOOKUPQA lily-only "<<main->GameClock()<<'\n';step=6;[[fallthrough]];
        case 6:
            if(!AIsSeedUsable(ACOFFEE_BEAN))break;
            ACard(ACOFFEE_BEAN,2,1);request=AvZNext::LastRequestId();step=7;break;
        case 7:{
            if(!accepted("planted"))break;
            assert(requireType(2,1,AICE_SHROOM)==iceId);int coffee=requireType(2,1,ACOFFEE_BEAN);
            wildcard(2,1,AICE_SHROOM);assert(AGetPlantIndex(2,1,AWALL_NUT)==(original?-2:-1));
            std::cerr<<"PLANTLOOKUPQA coffee "<<main->GameClock()<<" coffee="<<coffee<<'\n';
            AvZNext::RequestStop();break;}
        default:assert(false);
        }
    });
}
