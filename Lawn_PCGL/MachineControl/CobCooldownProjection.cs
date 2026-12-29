#if PVZ_MACHINE_CONTROL
using System;
using Sexy.TodLib;

namespace Lawn.MachineControl;

// Remaining updates to the ordinary visible ready state, conditional on the
// cannon surviving uninterrupted and the current game tick rate. No game
// update, RNG call, fake ready event, timer write, or enemy information.
internal static class CobCooldownProjection
{
    // Use the same single precision repeated additions as Reanimation.Update,
    // not a nominal original-game CD or rounded animation-time division.
    internal static int? AnimationSteps(float time,float rate,int frames,float stepSeconds,int loops)
    {
        if(!float.IsFinite(time)||time<0||time>1||!float.IsFinite(rate)||rate<=0||
           frames<=0||frames>1000||!float.IsFinite(stepSeconds)||stepSeconds<=0||loops<0)return null;
        if(loops>0)return 0;
        float increment=stepSeconds*rate/frames;
        if(!float.IsFinite(increment)||increment<=0)return null;
        if(time>=1)return 0;
        for(int n=1;n<=2000;n++)
        {
            float next=time+increment;
            if(next<=time)return null;
            if(next>=1)return n;
            time=next;
        }
        return null;
    }
    internal static int? FromState(PlantState state,int countdown,int shooting,int? animSteps,int? chargeSteps)
    {
        if(state==PlantState.CobcannonReady)return 0;
        if(state==PlantState.CobcannonLoading)
            return animSteps is >=0 and <=2000?animSteps.Value+1:null;
        if(chargeSteps is not (>=1 and <=2000))return null;
        if(state==PlantState.CobcannonArming)
            return countdown is >=0 and <=3000?Math.Max(1,countdown)+chargeSteps.Value:null;
        // Plant.UpdateShooting is before the countdown decrement. On the
        // transition tick Firing -> Arming sets 3000, decremented to 2999 by
        // the same UpdateAbilities; the ready cue is one tick after charge
        // animation reaches its loop count, with first charge update already
        // included in the Arming transition tick.
        if(state==PlantState.CobcannonFiring&&shooting is >=1 and <=206&&animSteps is >=0 and <=2000)
            return Math.Max(shooting,animSteps.Value+1)+2999+chargeSteps.Value;
        return null;
    }
    internal static int? Observe(Plant p)
    {
        if(p==null||p.mSeedType!=SeedType.Cobcannon||!p.mVisible||p.mDead||p.mSquished||p.mIsAsleep||
           p.mOnBungeeState!=PlantOnBungeeState.NotOnBungee||p.NotOnGround())return null;
        if(p.mState==PlantState.CobcannonReady)return 0;
        var r=p.mBodyReanimID;
        if(r is not {mActive:true,mDead:false,mDefinition:not null})return null;
        const float chargeRate=12f; // stock Plant.UpdateCobCannon
        float dt=ReanimatorXnaHelpers.SECONDS_PER_UPDATE;
        int? animation=null,charge=null;
        if(p.mState is PlantState.CobcannonLoading or PlantState.CobcannonFiring)
        {
            if(r.mLoopType!=ReanimLoopType.PlayOnceAndHold||r.mLoopCount is <0 or >1||
               r.mAnimRate!=chargeRate)return null;
            string track=p.mState==PlantState.CobcannonLoading
                ?GlobalMembersReanimIds.ReanimTrackId_anim_charge:GlobalMembersReanimIds.ReanimTrackId_anim_shooting;
            if(!r.TrackExists(track))return null;
            r.GetFramesForLayer(track,out short start,out short count);
            if(r.mFrameStart!=start||r.mFrameCount!=count)return null;
            animation=AnimationSteps(r.mAnimTime,r.mAnimRate,r.mFrameCount,dt,r.mLoopCount);
        }
        if(p.mState is PlantState.CobcannonArming or PlantState.CobcannonFiring)
        {
            string track=GlobalMembersReanimIds.ReanimTrackId_anim_charge;
            if(!r.TrackExists(track))return null;
            r.GetFramesForLayer(track,out _,out short count);
            charge=AnimationSteps(0f,chargeRate,count,dt,0);
        }
        return FromState(p.mState,p.mStateCountdown,p.mShootingCounter,animation,charge);
    }
}
#endif
