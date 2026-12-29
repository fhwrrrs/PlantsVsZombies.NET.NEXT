#if PVZ_MACHINE_CONTROL
using System;
using System.Collections.Generic;
using System.Globalization;
using Sexy;

namespace Lawn.MachineControl;

// Only created after an explicit v2 host request. All mutation of game state
// is delegated to the exact ordinary collect click and verified by identity.
internal sealed class AutoCollect
{
    internal const int DefaultInterval=10, DefaultMask=63, MaxInterval=3000;
    private const int MaxReceipts=32, MaxAttemptsPerScan=8;
    internal bool Enabled {get;private set;}
    private int interval=DefaultInterval,mask=DefaultMask;
    private Board board;
    private int lastChecked=-1,lastScan=-1,nextIndex;
    private long attempted,collected,skippedBusy,scans;
    private readonly long[] counts=new long[6];
    private readonly Queue<Receipt> receipts=new();
    private Receipt last;
    private sealed record Receipt(long sequence,long epoch,int tick,int id,int type,string kind,float x,float y,string result);

    internal static bool Valid(int enabled,int interval,int mask) =>
        enabled is 0 or 1 && interval is >=1 and <=MaxInterval && mask is >=0 and <=DefaultMask;

    internal static bool Parse(string[] a,out int enabled,out int interval,out int mask)
    {
        enabled=interval=mask=0;
        return a.Length==5&&a[0]=="autocollect"&&a[1]=="config"&&
            int.TryParse(a[2],NumberStyles.None,CultureInfo.InvariantCulture,out enabled)&&
            int.TryParse(a[3],NumberStyles.None,CultureInfo.InvariantCulture,out interval)&&
            int.TryParse(a[4],NumberStyles.None,CultureInfo.InvariantCulture,out mask)&&Valid(enabled,interval,mask);
    }

    internal void Configure(int enable,int ticks,int kinds)
    {
        Enabled=enable!=0;interval=ticks;mask=kinds;
    }

    internal object Configured() => new {ok=true,result="configured",enabled=Enabled,interval,mask};
    internal static object Status(AutoCollect a) => new {
        ok=true,enabled=a?.Enabled??false,interval=a?.interval??DefaultInterval,mask=a?.mask??DefaultMask,
        attempted=a?.attempted??0L,collected=a?.collected??0L,scans=a?.scans??0L,skippedBusy=a?.skippedBusy??0L,
        byType=new {silver=a?.counts[0]??0L,gold=a?.counts[1]??0L,diamond=a?.counts[2]??0L,
            sun=a?.counts[3]??0L,smallSun=a?.counts[4]??0L,largeSun=a?.counts[5]??0L},
        last=a?.last,receipts=a?.receipts.ToArray()??Array.Empty<Receipt>()
    };

    internal static bool Eligible(Coin c,int kinds)
    {
        if(c==null||c.mDead||!c.mVisible||c.mIsBeingCollected)return false;
        int type=(int)c.mType;
        return type is >=1 and <=6 && (kinds&(1<<(type-1)))!=0;
    }

    internal void Step(LawnApp app,long epoch,int tick,bool active,bool scriptedInput,Func<LawnApp,Coin,string> click)
    {
        // No per-tick scan, iterator, receipt or click when disabled/mask-zero.
        if(!Enabled||mask==0||!active||app==null)return;
        Board b=app.mBoard;
        if(b==null)return;
        if(!ReferenceEquals(board,b)||tick<lastChecked)
        {
            board=b;lastChecked=lastScan=-1;nextIndex=0;
        }
        if(lastChecked==tick)return;
        lastChecked=tick;
        if(lastScan>=0&&(long)tick-lastScan<interval)return;

        var wm=app.mWidgetManager;
        if(scriptedInput||app.mTodCheatKeys||b.mCursorObject==null||b.mCursorObject.mCursorType!=CursorType.Normal||
            wm==null||wm.mActualDownButtons!=0||wm.mDownButtons!=0||wm.mLastDownWidget!=null||
            wm.mLastInputUpdateCnt==wm.mUpdateCnt)
        {skippedBusy++;return;}

        scans++;lastScan=tick;
        int count=b.mCoins.Count;
        if(count==0){nextIndex=0;return;}
        // Round-robin when an overlap prevents ordinary identity-checked clicks.
        // At most one actual click per tick; bounded failed hit tests avoid
        // pathological pickup piles starving the game thread.
        int start=nextIndex%count,tries=0;
        for(int i=0;i<count;i++)
        {
            int index=(start+i)%count;
            Coin c=b.mCoins[index];
            if(!Eligible(c,mask))continue;
            float x=c.mPosX,y=c.mPosY;
            float cx=(x+c.mWidth/2f)*Constants.S,cy=(y+c.mHeight/2f)*Constants.S;
            if(!float.IsFinite(cx)||!float.IsFinite(cy)||cx<0||cy<0||cx>=b.mWidth||cy>=b.mHeight)continue;

            int id=c.ControlId,type=(int)c.mType;
            attempted++;tries++;
            string result=click(app,c);
            var receipt=new Receipt(attempted,epoch,tick,id,type,c.mType.ToString(),x,y,result);
            receipts.Enqueue(receipt);if(receipts.Count>MaxReceipts)receipts.Dequeue();
            if(result=="collected")
            {
                collected++;counts[type-1]++;last=receipt;
            }
            nextIndex=(index+1)%count;
            // Even unconfirmed native click may have acted: do not click again.
            if(result!="occluded"||tries>=MaxAttemptsPerScan)return;
        }
    }
}
#endif
