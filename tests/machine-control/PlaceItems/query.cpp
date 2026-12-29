#include <avz.h>
#include <stdexcept>
void AScript(){
    AConnect(ATime(1,0),[]{
        // Independent source-level equivalents of ordinary ladder/crater queries.
        bool ladder=false,crater=false,unsupported=false;
        for(auto& item:aAlivePlaceItemFilter){
            if(item.Type()==APlaceItemType::LADDER){
                ladder=item.Row()==1&&item.Col()==2;
                try{(void)item.Value();}catch(const std::runtime_error&){unsupported=true;}
            }
            if(item.Type()==APlaceItemType::CRATER)
                crater=item.Row()==4&&item.Col()==8&&item.Value()==17999;
        }
        if(!ladder||!crater||!unsupported)throw std::runtime_error("wrong item projection");
        AvZNext::RequestStop();
    });
}
