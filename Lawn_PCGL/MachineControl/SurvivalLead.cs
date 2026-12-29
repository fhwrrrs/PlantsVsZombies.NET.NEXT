#if PVZ_MACHINE_CONTROL
namespace Lawn.MachineControl;

internal static class SurvivalLead
{
    // Flag warning 1 -> spawn in the same update. In ordinary waves a HP trigger can lower
    // an uncommitted >200 timer to 200 but cannot shorten an already <=200 timer.
    internal static int? Remaining(int wave,int cd,int huge,bool flag,int hpThreshold)
    {
        if(huge>0)return huge;
        if(cd<=0 || flag)return null;
        if(wave==0&&hpThreshold<0 || cd<=200)return cd;
        return null;
    }
}
#endif
