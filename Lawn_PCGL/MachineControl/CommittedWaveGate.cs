#if PVZ_MACHINE_CONTROL
namespace Lawn.MachineControl;

// Use only actual, committed survival countdowns. Do not call UpdateZombieSpawning or inspect upcoming rosters.
// Re-read on every tick; never compute an advance from predicted damage or elapsed wall time.
internal static class CommittedWaveGate
{
    internal static int? Read(LawnApp app,bool active)
    {
        if(!active||!app.IsSurvivalMode()||app.UsesLastStandRules())return null;
        var b=app.mBoard;
        if(b.mCurrentWave>=b.mNumWaves||b.mCurrentWave<0)return null;
        return SurvivalLead.Remaining(b.mCurrentWave,b.mZombieCountDown,b.mHugeWaveCountDown,b.IsFlagWave(b.mCurrentWave),b.mZombieHealthToNextWave);
    }
}
#endif
