#if PVZ_MACHINE_CONTROL
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;

namespace Lawn.MachineControl;

internal sealed class WaveControl
{
    internal readonly record struct Card(int Seed,int Row,int Col);
    internal sealed record Op(string Verb,int[] Args);
    private sealed record Order(long Id,int Wave,int Offset,Op Action)
    { public long? Target; public bool Waiting; }
    private readonly List<Order> pending=new(),armed=new();
    private List<(int W,int O,Op A)> staged;
#if PVZ_AVZ_PRIVATE_COMPAT
    internal bool PrivateHasPending => pending.Count!=0||armed.Count!=0||staged!=null;
#endif
    private readonly Dictionary<long,object> results=new();
    private readonly Queue<long> done=new();
    private long epoch=-1,serial;
    private int tick,wave,total;
    private int? anchor,lead;
    internal int? Anchor => anchor;
    internal int? Lead => lead;
    private bool active,observed,chooser;
    private int previousWave;
    private object board;
    private readonly Queue<(long Seq,string Kind,int Tick,int Wave)> events=new();
    private long sequence;
    private static bool N(string s,out int n)=>int.TryParse(s,NumberStyles.None,CultureInfo.InvariantCulture,out n);
    private static bool S(string s,out int n)=>int.TryParse(s,NumberStyles.AllowLeadingSign,CultureInfo.InvariantCulture,out n);
    private void Event(string kind)
    {
        events.Enqueue((++sequence,kind,tick,wave));
        if(events.Count>64)events.Dequeue();
    }
    private void Finish(Order o,string value)
    {
        results[o.Id]=new {ok=true,id=o.Id,result=value,observedTick=tick,wave=o.Wave,offset=o.Offset};
        done.Enqueue(o.Id);
        if(done.Count>256)results.Remove(done.Dequeue());
    }
    private static bool Seed(int n)=>(n is >=0 and <=87) || (n is >=101 and <=110);
    private static bool Grid(int r,int c)=>r is >=1 and <=6 && c is >=1 and <=9;
    private static bool Pairs(int[] n,int skip)
    {
        if((n.Length-skip)%2!=0||n.Length<=skip||n.Length-skip>108)return false;
        var seen=new HashSet<(int,int)>();
        for(int i=skip;i<n.Length;i+=2)if(!Grid(n[i],n[i+1])||!seen.Add((n[i],n[i+1])))return false;
        return true;
    }
    private static Op ParseOp(string[] a,int first)
    {
        if(first>=a.Length)return null;
        int[] n=new int[a.Length-first-1];
        for(int i=0;i<n.Length;i++)if(!N(a[first+i+1],out n[i]))return null;
        bool valid=a[first] switch {
            "shovel"=>n.Length is 2 or 3 or 4&&Grid(n[0],n[1])&&(n.Length==2||(n.Length==4?n[2] is >=0 and <=48:n[2] is >=0 and <=47))&&(n.Length<4||n[3]>=0),
            "cobshovel"=>n.Length==3&&Grid(n[0],n[1])&&n[1]<9&&n[2]>=0,
            "card"=>n.Length==3&&Seed(n[0])&&Grid(n[1],n[2]),
            "cardany"=>n.Length<=49&&n.Length>=3&&Seed(n[0])&&Pairs(n,1),
            "list"=>n.Length>=3&&n[0] is >=1 and <=24&&Pairs(n,1),
            "auto"=>n.Length==1&&n[0] is >=1 and <=24,
            "rawcob"=>n.Length==4&&Grid(n[0],n[1])&&n[2] is >=1 and <=6&&n[3] is >=50 and <=950,
            "rawrecover" or "rawcobid"=>n.Length==5&&Grid(n[0],n[1])&&n[1]<9&&n[2] is >=1 and <=6&&n[3] is >=50 and <=950&&n[4]>=0,
            "fire" or "recover" or "boundfire" or "boundrecover"=>n.Length==3&&n[0] is >=1 and <=24&&n[1] is >=1 and <=6&&n[2] is >=50 and <=950,
            "ice"=>Pairs(n,0),
            "coffee"=>n.Length==0,
            "coffeeid"=>n.Length==4&&Grid(n[0],n[1])&&n[2]<=47&&n[3]>=0,
            "collectcfg"=>n.Length==3&&n[0] is 0 or 1&&n[1] is >=1 and <=3000&&n[2]>=0&&(n[2]&~(63|(1<<16)|(1<<22)))==0,
            _=>false
        };
        return valid?new Op(a[first],n):null;
    }

    public void Step(object identity,long currentEpoch,bool isActive,int now,int waveNow,int count,Func<Card,string> apply,
        int? confirmedLead=null,bool canStage=false,Func<Op,string> perform=null,bool intro=false,Action attempt=null)
    {
        tick=now;total=count;wave=waveNow;
        bool changed=currentEpoch!=epoch,same=ReferenceEquals(identity,board),firstActivation=same&&!active&&isActive&&wave==0;
        chooser=canStage;lead=isActive?confirmedLead:null;
        if(changed)
        {
            foreach(var o in pending)Finish(o,"cancelled-state-changed");
            pending.Clear();anchor=null;epoch=currentEpoch;Event("epoch");
        }
        if(!same || !isActive&&!intro&&!canStage)
        {
            staged=null;
            foreach(var o in armed)Finish(o,"cancelled-before-start");
            armed.Clear();
        }
        if(!canStage)staged=null;
        if(isActive&&armed.Count!=0)
        {
            if(firstActivation)pending.AddRange(armed);
            else foreach(var o in armed)Finish(o,"cancelled-before-start");
            armed.Clear();
        }
        if(!changed&&same&&isActive&&active&&observed&&previousWave!=wave)
        {anchor=previousWave+1==wave?tick:null;Event("wave");}
        active=isActive;observed=true;previousWave=wave;board=identity;
        for(int i=0;i<pending.Count;)
        {
            var o=pending[i];
            if(!o.Target.HasValue && o.Offset<0 && o.Wave==wave+1 && lead.HasValue)
            {
                if(lead.Value== -o.Offset)o.Target=tick;
                else if(lead.Value< -o.Offset){attempt?.Invoke();Finish(o,"missed-lead");pending.RemoveAt(i);continue;}
            }
            if(!o.Target.HasValue&&o.Offset>=0&&o.Wave==wave&&anchor.HasValue)o.Target=(long)anchor.Value+o.Offset;
            if(!o.Target.HasValue&&(o.Wave<wave||o.Wave==wave&&o.Offset<0)
                 || !o.Waiting&&o.Target.HasValue&&o.Target.Value<tick)
            {attempt?.Invoke();Finish(o,o.Offset<0?"missed-lead":"missed-time");pending.RemoveAt(i);continue;}
            if(!o.Waiting&&o.Target!=tick){i++;continue;}
            attempt?.Invoke(); // due input, even if rejected before the operation callback
            string r=Execute(o,apply,perform);
            if(r=="waiting-for-ready"&&(o.Action.Verb is "recover" or "rawrecover" or "boundrecover")){o.Waiting=true;i++;continue;}
            Finish(o,r);pending.RemoveAt(i);
        }
    }

    private string Execute(Order o,Func<Card,string> apply,Func<Op,string> perform)
    {
        string r;
        if(!active)r="inactive";
        // The original reserves a particular cooling cannon. We can observe real readiness
        // but cannot promise that reservation order across simultaneous operators. Reject
        // competing cannon actions rather than silently fire from a different formation.
        else if(o.Action.Verb is "rawcob" or "rawcobid" or "rawrecover" or "cobshovel" or "fire" or "recover" or "boundfire" or "boundrecover" or "list" or "auto" &&
                    pending.Any(x=>x.Id!=o.Id&&x.Waiting&&(
                        x.Action.Verb=="recover" || x.Action.Verb=="rawrecover"&&
                        (o.Action.Verb is not ("rawcob" or "rawcobid" or "rawrecover" or "cobshovel") ||
                         x.Action.Args[0]==o.Action.Args[0]&&x.Action.Args[1]==o.Action.Args[1]))))
                r="cob-reservation-unsupported";
        else if(o.Action.Verb=="card"){var a=o.Action.Args;r=apply(new Card(a[0],a[1],a[2]));}
        else r=perform?.Invoke(o.Action)??"unsupported";
        return r;
    }

    // Valid only inside an explicitly held ordinary pre-update tick. Same
    // validation and native input dispatch as scheduled orders; no writes to
    // the play clock or private game state.
    internal object ExactNow(string[] fields,Func<Card,string> apply,Func<Op,string> perform,Action attempt,Func<int?> proof=null,Func<object> view=null)
    {
        if(!active||fields.Length<5||!long.TryParse(fields[2],NumberStyles.None,CultureInfo.InvariantCulture,out long e)||e!=epoch||
            !N(fields[3],out int n)||n!=tick)return Protocol.Error("sync-stale-observation");
        var op=ParseOp(fields,4);
        if(op==null||proof!=null&&op.Verb!="card")return Protocol.Error("invalid-action");
        if(pending.Count>=256)return Protocol.Error("queue-full");
        var order=new Order(++serial,0,tick,op){Target=tick};
        attempt?.Invoke();string result=Execute(order,apply,perform);
        if(result=="waiting-for-ready"&&(op.Verb is "recover" or "rawrecover" or "boundrecover"))
        {order.Waiting=true;pending.Add(order);}
        else Finish(order,result);
        if(view!=null)return new {ok=true,id=order.Id,epoch,scheduledTick=tick,result="queued",plantView=result=="planted"?view():null};
        if(proof!=null)return new {ok=true,id=order.Id,epoch,scheduledTick=tick,result="queued",plantIdentity=result=="planted"?proof():null};
        return new {ok=true,id=order.Id,epoch,scheduledTick=tick,result="queued"};
    }

    private bool ValidWave(int w,int offset)=>w>=1&&w<=total&&offset is >=-1800 and <=30000;
    private object Queue(int w,int offset,Op op,bool absolute)
    {
        if(!absolute)
        {
            if(!ValidWave(w,offset)||w<wave||w==wave&&(offset<0||!anchor.HasValue||(long)anchor.Value+offset<=tick))
                return Protocol.Error("wave-time-unavailable");
            // Request is polled after Step: an event due on this exact tick has already passed.
            if(offset<0&&w==wave+1&&lead.HasValue&&lead.Value<= -offset)return Protocol.Error("missed-lead");
        }
        if(pending.Count>=256)return Protocol.Error("queue-full");
        var o=new Order(++serial,w,offset,op){Target=absolute?offset:w==wave&&offset>=0&&anchor.HasValue?(long)anchor.Value+offset:null};
        pending.Add(o);
        return new {ok=true,id=o.Id,epoch,scheduledTick=o.Target,result="queued"};
    }
    private object Stage(string[] a)
    {
        if(!chooser||board==null||active)return Protocol.Error("not-choosing");
        if(a.Length==2&&a[1]=="begin")
        {
            if(armed.Count!=0||staged!=null)return Protocol.Error("stage-busy");
            staged=new();return new {ok=true,result="staging"};
        }
        if(a.Length==2&&a[1]=="abort")
        {
            foreach(var o in armed)Finish(o,"cancelled-before-start");armed.Clear();staged=null;return new {ok=true,result="aborted"};
        }
        if(staged==null)return Protocol.Error("no-stage");
        if(a.Length==2&&a[1]=="arm")
        {
            if(staged.Count==0)return Protocol.Error("empty-stage");
            foreach(var row in staged)armed.Add(new Order(++serial,row.W,row.O,row.A));
            staged=null;return new {ok=true,result="armed",ids=armed.Select(o=>o.Id).ToArray()};
        }
        if(a.Length>=5&&a[1]=="add"&&N(a[2],out int w)&&S(a[3],out int offset)&&ValidWave(w,offset)&&
            ParseOp(a,4) is Op action && staged.Count<256)
        {staged.Add((w,offset,action));return new {ok=true,result="staged",count=staged.Count};}
        staged=null;return Protocol.Error("invalid-stage-cleared");
    }
    internal object Request(string line,Func<object> snapshot)
    {
        var a=line.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        if(a.Length==1&&a[0]=="capabilities")return new {ok=true,protocol=2,
            capabilities=new[]{"snapshot.atomic","frame.visible.delta","frame.place-items","frame.ordinary-drops","autocollect.ordinary-drops","frame.seed-cd","frame.zombie-detail","frame.grid-cooldown","frame.zombie-state","frame.zombie-geometry","frame.plant-geometry","frame.plant-position","frame.grid-centers","frame.entity-health","frame.plant-reject","runtime.now","hud.native","hud.original-board-map","shovel.ordinary","shovel.visible-identity","events","card.real-time","card.alternatives","card.wave.nonnegative","wave.committed-lead","stage","plan.stage","plan.waveop","plan.rounds","deck","deck.roster-preview","deck.roster-select","cob","cob.raw-recover","cob.wave-raw","cob.tick-bound","cob.safe-shovel","cob.bound-list-recover","runtime.sync-tick","coffee.identity","frame.cob-ready","frame.cob-cooldown","frame.cob-state","frame.cob-state-countdown","frame.seed-cost","frame.seed-base-recharge","events.plant-effects","events.board-keys","events.board-key-held-v1","events.board-key-mouse","menu.ordinary","card.visible-identity","events.cob-impacts","ice-fill","autocollect","ack"},
            ordinaryOnly=true,maxPending=256,anchor="first-pre-update-after-observed-spawn"};
        if(a.Length==1&&a[0]=="snapshot")return new {ok=true,protocol=2,epoch,tick,active,wave,waveStart=anchor,
            confirmedNextWaveIn=lead,canStage=chooser,eventSequence=sequence,state=snapshot()};
        if(a.Length>0&&a[0]=="stage")return Stage(a);
        if(a.Length==2&&a[0]=="events"&&long.TryParse(a[1],NumberStyles.None,CultureInfo.InvariantCulture,out long after))
        {
            if(after>sequence||events.Count>0&&after<events.Peek().Seq-1)return Protocol.Error("resnapshot-required");
            return new {ok=true,next=sequence,events=events.Where(e=>e.Seq>after).Select(e=>new{seq=e.Seq,kind=e.Kind,tick=e.Tick,wave=e.Wave}).ToArray()};
        }
        if(a.Length==2&&a[0]=="ack"&&long.TryParse(a[1],NumberStyles.None,CultureInfo.InvariantCulture,out long id))
            return results.TryGetValue(id,out var r)?r:pending.Any(o=>o.Id==id)||armed.Any(o=>o.Id==id)?new {ok=true,id,result="pending"}:Protocol.Error("unknown-id");
        bool op=a.Length>=5&&(a[0]=="waveop"||a[0]=="nowop"||a[0]=="tickop");
        if((!op&&(a.Length!=7||a[0]!="wavecard"&&a[0]!="tickcard"&&a[0]!="nowcard"))||
            !long.TryParse(a[1],NumberStyles.None,CultureInfo.InvariantCulture,out long e)||!N(a[2],out int w)||!S(a[3],out int n))
            return Protocol.Error("invalid-v2-command");
        if(!active)return Protocol.Error("inactive");
        if(e!=epoch)return Protocol.Error("stale-epoch");
        Op action=op?ParseOp(a,4):ParseOp(a.Take(4).Concat(new[]{"card"}).Concat(a.Skip(4)).ToArray(),4);
        if(action==null)return Protocol.Error("invalid-action");
        if(a[0]=="nowcard"||a[0]=="nowop")
        {
            if(w>tick||n<1||n>256||(long)tick-w>n||tick==int.MaxValue)return Protocol.Error("expired-observation");
            return Queue(0,tick+1,action,true);
        }
        if(a[0]=="tickop"&&action.Verb is not ("rawcobid" or "rawrecover"))return Protocol.Error("unsupported-tickop");
        if(a[0]=="tickcard"||a[0]=="tickop")
        {
            if(w!=0||n<=tick||(long)n-tick>3000)return Protocol.Error("tick-out-of-range");
            return Queue(0,n,action,true);
        }
        // Keep old wavecard form intentionally nonnegative; signed scheduling uses waveop.
        if(!op&&n<0)return Protocol.Error("wave-time-unavailable");
        return Queue(w,n,action,false);
    }
}
#endif
