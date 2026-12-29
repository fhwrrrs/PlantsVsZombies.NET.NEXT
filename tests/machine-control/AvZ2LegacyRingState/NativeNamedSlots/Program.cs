using System;
using System.Security.Cryptography;
using Lawn.MachineControl;

static class Program
{
    static int tests;
    static void Assert(bool condition){if(!condition)throw new Exception("assertion failure");++tests;}
    static void Reject(Action action){try{action();}catch(ArgumentException){++tests;return;}catch(InvalidOperationException){++tests;return;}throw new Exception("expected rejection");}
    static string Sha(byte[] b)=>Convert.ToHexString(SHA256.HashData(b));
    static void Main()
    {
        // All byte payloads synthetic, not game saves. This pure native data
        // structure smoke independently proves exact storage/capacity rules.
        const string p=LegacyNamedHistory.Shallow;
        Reject(()=>new LegacyNamedHistory(p,1,13,7,false));
        Reject(()=>new LegacyNamedHistory(p,1,14,7,true));
        var h=new LegacyNamedHistory(p,1,13,7,true);Assert(h.Capacity==6);
        LegacyNamedHistory.Entry negative=null,previousZero=null;
        int[] keys={-2,0,2,4,6,8,0,2,4,6,8,0};
        for(int i=0;i<keys.Length;++i){
            int flag=-2+2*i;var t=h.Plan(flag);Assert(t.Key==keys[i]&&t.Slot==(t.Key==-2?5:t.Key/2)&&t.Sequence==i+1);
            byte[] bytes={checked((byte)i),1,2};string sha=Sha(bytes);
            var stamp=new LegacyNamedHistory.Stamp(42,i,20,20,2*(i+1),100*(i+1));
            LegacyNamedHistory.Entry e;
            if(i==0){
                var load=new LegacyNamedHistory.NormalLoaded(1,13,7,stamp,sha,true);
                Reject(()=>h.CaptureInitial(t,load with {Success=false},bytes));
                Reject(()=>h.CaptureInitial(t,load with {Sha="WRONG"},bytes));
                Reject(()=>h.CaptureInitial(t,load with {Profile=9},bytes));
                Reject(()=>h.CaptureNatural(t,new(1,13,7,stamp,sha,1,true),bytes));
                e=h.CaptureInitial(t,load,bytes);
            }else{
                var save=new LegacyNamedHistory.NaturalNormalWritten(1,13,7,stamp,sha,1,true);
                Reject(()=>h.CaptureNatural(t,save with {Success=false},bytes));
                Reject(()=>h.CaptureNatural(t,save with {Sha="WRONG"},bytes));
                Reject(()=>h.CaptureNatural(t,save with {Countdown=0},bytes));
                Reject(()=>h.CaptureInitial(t,new(1,13,7,stamp,sha,true),bytes));
                e=h.CaptureNatural(t,save,bytes);
            }
            bytes[0]=255;
            Assert(e.Sha==sha&&h.RestoreBytes(e)[0]==i);
            if(i==0)negative=e;
            if(i==1)previousZero=e;
            Assert(ReferenceEquals(h.Lookup(-2),negative));
        }
        Assert(h.Capacity==6&&h.Count==12&&h.Lookup(-2).Ticket.Slot==5);
        Assert(h.Lookup(0).Ticket.Sequence==12);Reject(()=>h.RestoreBytes(previousZero));
        Assert(h.Lookup(-8)==null);Reject(()=>h.Plan(-8));
        var target=h.Lookup(0);Reject(()=>h.StopAfterRestore(target,"WRONG"));
        byte[] c=h.RestoreBytes(target);c[0]=255;Assert(h.RestoreBytes(target)[0]==11);
        h.StopAfterRestore(target,target.Sha);Reject(()=>h.Plan(22));Reject(()=>h.RestoreBytes(target));
        var h2=new LegacyNamedHistory("4bbde52f6d0815bad5a5222ccae34434778ebe50f6d14bb2bc3a91d05928abb1",1,13,8,true);
        Assert(h2.Capacity==5&&h2.Lookup(-2)==null);Reject(()=>h2.Plan(-2));var p2=h2.Plan(2020);Assert(p2.Slot==0);Reject(()=>h2.Plan(2020));
        Console.WriteLine($"PASS native named slots: {tests} assertions; synthetic bytes only; no game or save I/O");
    }
}
