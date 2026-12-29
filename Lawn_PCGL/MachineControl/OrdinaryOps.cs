#if PVZ_MACHINE_CONTROL
using System;
using System.Collections.Generic;
using System.Linq;

namespace Lawn.MachineControl;

// A ready cannon is selected using the supplied order as tie breaker. A recovery
// operation simply re-polls normal visible readiness; it never advances the plant timer.
internal sealed class OrdinaryOps
{
    private readonly Dictionary<int,(int Row,int Col)[]> lists=new();
    private readonly Dictionary<int,int> next=new();
    private readonly IceControl ice=new();
    // Explicitly opted-in bound list recovery. Each queued operation owns one
    // observed native cannon identity until completion or the epoch changes.
    private sealed record BoundCob(int Row,int Col,int Id,int StartTick);
    private readonly Dictionary<WaveControl.Op,BoundCob> bound=new();
#if PVZ_AVZ_PRIVATE_COMPAT
    internal bool PrivateHasPending => bound.Count!=0||ice.Started;
#endif
    internal bool Reserved(int row,int col)=>bound.Values.Any(c=>c.Row==row&&c.Col==col);
    private long epoch=-1;
    internal void Epoch(long e)
    {
        if(epoch==e)return;
        epoch=e;lists.Clear();next.Clear();ice.Clear();bound.Clear();
    }
    private static IEnumerable<(int Row,int Col)> Pairs(int[] n,int start)
    {for(int i=start;i<n.Length;i+=2)yield return (n[i],n[i+1]);}
    private static IEnumerable<Plant> Cobs(Board b)=>b.mPlants.Where(p=>!p.mDead&&p.mVisible&&p.mSeedType==SeedType.Cobcannon);
    internal void After(LawnApp app,Func<WaveControl.Card,string> plant)
    {if(ice.Started)ice.Step(app,plant);}
    internal string Apply(LawnApp app,WaveControl.Op op,Func<WaveControl.Card,string> plant)
    {
        var b=app.mBoard;var n=op.Args;
        switch(op.Verb)
        {
            case "rawcob":return Reserved(n[0],n[1])?"cob-reservation-unsupported":CobControl.Fire(app,n[0],n[1],n[2],n[3]);
            case "rawcobid":
            case "rawrecover":
            {
                // Recheck the same cannon on each native tick; no cooldown advance.
                if(Reserved(n[0],n[1]))return "cob-reservation-unsupported";
                var c=Cobs(b).FirstOrDefault(p=>p.mRow+1==n[0]&&p.mPlantCol+1==n[1]);
                if(c==null)return "no-such-cob";
                if(c.ControlId!=n[4])return "cob-replaced";
                if(c.mState!=PlantState.CobcannonReady||c.NotOnGround())return op.Verb=="rawrecover"?"waiting-for-ready":"cob-not-ready";
                return CobControl.Fire(app,n[0],n[1],n[2],n[3]);
            }
            case "list":
            {
                if(bound.Count!=0)return "cob-reservation-unsupported";
                var list=Pairs(n,1).ToArray();
                if(list.Any(x=>!Cobs(b).Any(p=>p.mRow+1==x.Row&&p.mPlantCol+1==x.Col)))return "missing-cob";
                lists[n[0]]=list;next[n[0]]=0;return "configured";
            }
            case "auto":
            {
                if(bound.Count!=0)return "cob-reservation-unsupported";
                var list=Cobs(b).OrderBy(p=>p.mRow).ThenBy(p=>p.mPlantCol).Select(p=>(p.mRow+1,p.mPlantCol+1)).ToArray();
                if(list.Length==0)return "missing-cob";
                lists[n[0]]=list;next[n[0]]=0;return "configured";
            }
            case "fire":
            case "recover":
            {
                if(!lists.TryGetValue(n[0],out var list))return "no-cob-list";
                bool exists=false;
                for(int j=0;j<list.Length;j++)
                {
                    int k=(next[n[0]]+j)%list.Length;var s=list[k];
                    Plant p=b.mPlants.Find(p=>!p.mDead&&p.mVisible&&p.mSeedType==SeedType.Cobcannon&&p.mRow+1==s.Row&&p.mPlantCol+1==s.Col);
                    if(p==null)continue;
                    exists=true;
                    if(Reserved(s.Row,s.Col)||p.mState!=PlantState.CobcannonReady||p.NotOnGround())continue;
                    var result=CobControl.Fire(app,s.Row,s.Col,n[1],n[2]);
                    if(result=="fired")next[n[0]]=(k+1)%list.Length;
                    return result;
                }
                if(!exists)return "missing-cob";
                return op.Verb=="recover"?"waiting-for-ready":"cob-not-ready";
            }
            case "boundfire":
            case "boundrecover":
            {
                var columns=OrdinaryGridVisibility.CaptureColumns(app,b);
                bool Public(int c)=>c>=1&&c<columns.Length&&columns[c-1]&&columns[c];
                if(bound.TryGetValue(op,out var existing))
                {
                    var c=Cobs(b).FirstOrDefault(p=>p.mRow+1==existing.Row&&p.mPlantCol+1==existing.Col);
                    string result=!Public(existing.Col)?"cob-cooldown-unavailable":c==null?"missing-cob":c.ControlId!=existing.Id?"cob-replaced":
                        b.mMainCounter-existing.StartTick>=10000?"cob-recovery-expired":
                        CobCooldownProjection.Observe(c)!=0?"waiting-for-ready":CobControl.Fire(app,existing.Row,existing.Col,n[1],n[2]);
                    if(result!="waiting-for-ready")bound.Remove(op);
                    return result;
                }
                if(!lists.TryGetValue(n[0],out var list))return "no-cob-list";
                int? bestCd=null; int bestIndex=-1; Plant best=null;
                bool present=false,unknown=false;
                for(int i=0;i<list.Length;i++)
                {
                    int k=(next[n[0]]+i)%list.Length;var cell=list[k];
                    if(!Public(cell.Col)){unknown=true;continue;}
                    var c=Cobs(b).FirstOrDefault(p=>p.mRow+1==cell.Row&&p.mPlantCol+1==cell.Col);
                    if(c==null)continue;present=true;
                    if(Reserved(cell.Row,cell.Col))continue;
                    var cd=CobCooldownProjection.Observe(c);
                    if(!cd.HasValue){unknown=true;continue;}
                    if(!bestCd.HasValue||cd<bestCd){bestCd=cd;bestIndex=k;best=c;}
                    if(cd==0)break;
                }
                if(best==null)return unknown?"cob-cooldown-unavailable":!present?"missing-cob":"cob-reservation-unsupported";
                if(bestCd==0)
                {
                    string done=CobControl.Fire(app,best.mRow+1,best.mPlantCol+1,n[1],n[2]);
                    if(done=="fired")next[n[0]]=(bestIndex+1)%list.Length;
                    return done;
                }
                if(op.Verb=="boundfire")return "cob-not-ready";
                if(unknown)return "cob-cooldown-unavailable";
                bound.Add(op,new BoundCob(best.mRow+1,best.mPlantCol+1,best.ControlId,b.mMainCounter));
                next[n[0]]=(bestIndex+1)%list.Length;
                return "waiting-for-ready";
            }
            case "ice":
            {
                var s=ice.Start(app,Pairs(n,0));
                return s=="ice-started"?"configured":s;
            }
            case "coffee":return ice.Coffee(app,plant);
            default:return "unsupported";
        }
    }
}
#endif
