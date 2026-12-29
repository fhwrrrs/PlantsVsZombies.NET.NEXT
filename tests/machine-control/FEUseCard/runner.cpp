#include <avz_fe_grid.h>
#include <cassert>
#include <cstdlib>
// Actual pinned subset is generated from a local reference, not vendored.
#include "fe-reviewed.h"

void AScript() {
    AConnect([]{return true;}, [] {
        const int unknown=cresc::GridCooldownUnavailable;
        if (!std::getenv("PVZ_AVZ2_GRID_COOLDOWN")) {
            assert(cresc::GridCD(1,1)==unknown && !cresc::GridCooldownKnown(1,1));
        } else {
            assert(cresc::GridCD(1,1)==17000 && cresc::DoomCD(AGrid{1,1})==17000);
            assert(cresc::IceTrailCD(1,1)==2990 && cresc::IceTrailCD(1)==2990);
            assert(cresc::DoomCD(1,2)==0 && cresc::GridCD(1,2)==2990);
            assert(cresc::DoomCD(2,1)==1700 && cresc::IceTrailCD(2,1)==0);
            assert(cresc::GridCD(AGrid{2,2})==0 && cresc::GridCooldownKnown(2,2));
            assert(cresc::IceTrailCD(2)==unknown); // no proven row-wide timer
            assert(cresc::GridCD(1,3)==unknown && cresc::DoomCD(1,3)==unknown);
            assert(cresc::IceTrailCD(AGrid{1,3})==unknown && !cresc::GridCooldownKnown(AGrid{1,3}));
            assert(cresc::GridCD(0,1)==unknown && cresc::GridCD(1,10)==unknown);
        }
        AvZNext::RequestStop();
    });
}
