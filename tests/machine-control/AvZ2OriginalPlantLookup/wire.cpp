#include <avz.h>
#include <cassert>
#include <cstdlib>
void AScript(){
    assert(AGetPlantIndices({},APUMPKIN).empty()&&AGetPlantPtrs({},APUMPKIN).empty());
    AConnect([]{return true;},[]{
        const bool original=std::getenv("QA_ORIGINAL_PLANT_LOOKUP")!=nullptr;
        assert(AvZNext::OriginalPlantLookupActive()==original);
        auto m=AGetMainObject();auto a=m->PlantArray();assert(a.Count()==8);
        // Public dense ID order: lily/pea/pumpkin/cached normal, then two
        // ordinary/synthetic same-cell plants in reverse native list order.
        assert(AGetPlantIndex(3,6)==(original?1:0));
        assert(AGetPlantIndex(3,6,AWALL_NUT)==(original?-2:-1));
        assert(AGetPlantIndex(3,6,APUMPKIN)==2);
        assert(AGetPlantIndex(3,5)==(original?-1:3));
        assert(AGetPlantIndex(2,4)==(original?-1:4));
        assert(AGetPlantIndex(2,4,AWALL_NUT)==-1);
        assert(AGetPlantIndex(2,1)==5);
        // For the synthetic duplicate ordinary cell, private native order is
        // wallnut, pea. Single stops first; batch overwrites last.
        assert(AGetPlantIndex(1,1,APEASHOOTER)==(original?-2:6));
        assert(AGetPlantIndex(1,1)==(original?7:6));
        auto dup=AGetPlantIndices({{1,1},{1,1},{3,6},{2,4}},APEASHOOTER);
        assert((dup==std::vector<int>{6,6,1,-1}));
        auto wrong=AGetPlantIndices({{1,1},{1,1},{3,6},{2,4}},AWALL_NUT);
        assert((wrong==std::vector<int>{original?-2:7,original?-2:7,original?-2:-1,-1}));
        auto wildcard=AGetPlantIndices({{3,6},{2,4}},-1);
        assert((wildcard==std::vector<int>{original?-2:0,original?-1:4}));
        std::vector<int> out{100};AGetPlantIndices({{3,6},{3,6},{2,4}},APUMPKIN,out);
        assert((out==std::vector<int>{2,2,4}));
        std::vector<APlant*> ptrs;AGetPlantPtrs({{3,6},{3,6},{2,4}},APUMPKIN,ptrs);
        assert(ptrs.size()==3&&ptrs[0]==ptrs[1]&&ptrs[0]->Id()==a[2].Id()&&ptrs[2]->Id()==a[4].Id());
        bool failed=false;try{(void)AGetPlantIndex(1,9);}catch(const std::logic_error&){failed=true;}assert(failed==original);
        failed=false;try{(void)AGetPlantPtrs({{1,8},{1,9}},APEASHOOTER);}catch(const std::logic_error&){failed=true;}assert(failed==original);
        AvZNext::RequestStop();
    });
}
