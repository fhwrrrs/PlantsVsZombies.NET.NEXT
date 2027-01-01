using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;

namespace Lawn.MachineControl;
internal static class DelayedAshSlotOrder
{
    // Independently reconstruct only from the original QA empty-array journal.
    // No slot list or target ordering is accepted from the worker/host.
    private record Seen(int Slot,int Row,int Col,int Type,bool Dead,bool Squished);
    internal readonly record struct Current(int Id,int Row,int Col,int Type,bool Dead,bool Squished);
    internal static int[] Replay(IEnumerable<JsonElement> events,IEnumerable<Current> current)
    {
        var used=new Dictionary<int,Seen>();var ever=new HashSet<int>();var free=new List<int>();
        var released=new List<int>();var pending=new Queue<int>();
        int seq=0,next=0,active=0,lastGroup=0;
        void Need(bool ok){if(!ok)throw new InvalidOperationException("delayed ash native slot journal invalid");}
        foreach(var e in events){
            int Num(string key)=>e.GetProperty(key).GetInt32();
            bool Flag(string key)=>e.GetProperty(key).GetBoolean();
            string kind=e.GetProperty("kind").GetString();
            Need(Num("seq")==++seq);int count=Num("count");Need(count>=0&&count<=1024);
            if(kind=="origin"){Need(seq==1&&count==0&&used.Count==0);continue;}
            Need(seq>1);
            if(kind=="release-begin"){
                int group=Num("group");var ids=e.GetProperty("ids").EnumerateArray().Select(x=>x.GetInt32()).ToArray();
                Need(active==0&&group==lastGroup+1&&count==used.Count&&ids.Length>0&&
                     ids.Distinct().Count()==ids.Length&&ids.ToHashSet().SetEquals(used.Where(x=>x.Value.Dead).Select(x=>x.Key)));
                active=lastGroup=group;pending=new Queue<int>(ids);released.Clear();continue;
            }
            if(kind=="release-end"){
                Need(active!=0&&Num("group")==active&&pending.Count==0&&count==used.Count);
                free.AddRange(released.OrderBy(s=>s));active=0;continue;
            }
            int groupId=Num("group"),id=Num("id"),row=Num("row"),col=Num("col"),type=Num("type");
            bool dead=Flag("dead"),squished=Flag("squished");
            Need(id>=0&&row>=0&&row<6&&col>=0&&col<9&&type>=0&&type<=95);
            if(kind=="allocated"){
                Need(active==0&&groupId==0&&ever.Add(id)&&!dead&&!squished&&Num("hp")>0&&count==used.Count+1);
                int slot=free.Count>0?free[^1]:next++;
                if(free.Count>0)free.RemoveAt(free.Count-1);
                Need(slot>=0&&slot<1024&&!used.Values.Any(x=>x.Slot==slot));
                used.Add(id,new(slot,row,col,type,false,false));continue;
            }
            Need(used.TryGetValue(id,out var state)&&state.Row==row&&state.Col==col&&state.Type==type&&count==used.Count);
            if(kind=="dead"){
                Need(active==0&&groupId==0&&!state.Dead&&dead&&squished==state.Squished);used[id]=state with{Dead=true};
            }else if(kind=="squished"){
                Need(active==0&&groupId==0&&!state.Dead&&!state.Squished&&!dead&&squished);used[id]=state with{Squished=true};
            }else if(kind=="release"){
                Need(active!=0&&groupId==active&&pending.Count>0&&pending.Dequeue()==id&&state.Dead&&dead&&squished==state.Squished);
                released.Add(state.Slot);used.Remove(id);
            }else Need(false);
        }
        Need(seq>0&&active==0);
        var snapshot=current.ToArray();Need(snapshot.Length==used.Count&&snapshot.Select(x=>x.Id).Distinct().Count()==snapshot.Length);
        foreach(var p in snapshot)Need(used.TryGetValue(p.Id,out var state)&&state.Row==p.Row&&state.Col==p.Col&&state.Type==p.Type&&state.Dead==p.Dead&&state.Squished==p.Squished);
        return used.Where(x=>!x.Value.Dead&&!x.Value.Squished).OrderBy(x=>x.Value.Slot).Select(x=>x.Key).ToArray();
    }
}
internal sealed class DelayedAshScope
{
    internal readonly record struct Card(long Epoch,int Tick,int Type,int Row,int Col,int Id);
    internal readonly record struct Owner(int Id,int Type,int Row,int Col,bool State2,bool Eligible,int Countdown);
    internal readonly record struct Result(string Status,int Id,int Row,int Col,int ProofTick,int Before,int After);
    private readonly record struct Pending(long Epoch,int Called,int Type,int Row,int Col,int Id,int Target);
    private readonly Dictionary<int,Card> cards=new();
    private readonly Dictionary<int,Pending> pending=new();
    private readonly HashSet<int> used=new(),corrected=new();
    private long epoch=-1;
    internal bool Reserved(int id)=>used.Contains(id)||corrected.Contains(id);
    internal void Clear(){epoch=-1;cards.Clear();pending.Clear();used.Clear();corrected.Clear();}
    internal void Begin(long e){Clear();if(e<0)throw new InvalidOperationException("delayed ash bad epoch");epoch=e;}
    private static void Need(bool ok){if(!ok)throw new InvalidOperationException("delayed ash authorization or identity mismatch");}
    internal void Observe(Card p){
        Need(p.Epoch==epoch&&p.Tick>=0&&p.Type is 14 or 15&&p.Row is >=1 and <=6&&p.Col is >=1 and <=9&&p.Id>=0);
        foreach(var id in cards.Where(x=>p.Tick-x.Value.Tick>240).Select(x=>x.Key).ToArray())cards.Remove(id);
        Need(cards.Count<64&&!cards.ContainsKey(p.Id)&&!used.Contains(p.Id)&&!corrected.Contains(p.Id));cards.Add(p.Id,p);
    }
    private bool Own(Owner p,int tick,out Card c)=>cards.TryGetValue(p.Id,out c)&&c.Epoch==epoch&&
            c.Type==p.Type&&c.Row==p.Row&&c.Col==p.Col&&tick>=c.Tick&&tick-c.Tick<=240;
    internal int Register(long e,int tick,int type,int row,int col,int id,int target,IReadOnlyList<Owner> ordered){
        Need(e==epoch&&tick>=0&&tick<=int.MaxValue-100&&target==tick+100&&type is 14 or 15&&
             pending.Count<16&&used.Count<4096&&!used.Contains(id));
        var p=ordered.Where(x=>x.Id==id&&x.Type==type&&x.Row==row&&x.Col==col&&x.Eligible).ToArray();
        Need(p.Length==1&&Own(p[0],tick,out var proof));
        Card c=cards[id];Need(tick-c.Tick is >3 and <=120);
        pending.Add(id,new(e,tick,type,row,col,id,target));used.Add(id);return c.Tick;
    }
    private Pending At(long e,int tick,int type,int row,int col,int id,int target){
        Need(e==epoch&&pending.TryGetValue(id,out var p));
        var q=pending[id];Need(q==new Pending(e,target-100,type,row,col,id,target)&&tick==target-10);
        return q;
    }
    internal Result Inspect(long e,int tick,int type,int row,int col,int id,int target,IReadOnlyList<Owner> ordered){
        _=At(e,tick,type,row,col,id,target);
        var selected=ordered.Where(x=>x.Type==type&&x.State2).Take(1).ToArray();
        if(selected.Length==0)return new("no-candidate",-1,-1,-1,-1,-1,-1);
        var p=selected[0];Need(p.Countdown>=0&&p.Countdown<=10000);
        int proofTick=Own(p,tick,out var proof)?proof.Tick:-1;
        if(p.Countdown is <7 or >13)return new("outside-tolerance",p.Id,p.Row,p.Col,proofTick,p.Countdown,p.Countdown);
        Need(p.Eligible&&proofTick>=0&&!corrected.Contains(p.Id));
        return new("eligible",p.Id,p.Row,p.Col,proofTick,p.Countdown,p.Countdown);
    }
    internal Result Apply(long e,int tick,int type,int row,int col,int id,int target,IReadOnlyList<Owner> ordered,
                          int expectedId,int expectedProofTick,int expectedCountdown,Func<int,bool> reserved,Func<int,int> correctToTen){
        // Compare independent host and fresh native order/identity at the exact held tick.
        var result=Inspect(e,tick,type,row,col,id,target,ordered);
        Need((result.Id,result.ProofTick,result.Before)==(expectedId,expectedProofTick,expectedCountdown));
        if(result.Status=="eligible"){
            Need(!reserved(result.Id));
            int actual=correctToTen(result.Id);
            Need(actual==10);corrected.Add(result.Id);result=result with{Status="corrected",After=actual};
        }
        pending.Remove(id);return result;
    }
}