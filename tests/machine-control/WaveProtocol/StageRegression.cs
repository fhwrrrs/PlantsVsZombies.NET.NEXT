using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using Lawn.MachineControl;

// Isolates eligibility/ordering from graphics and tests intersections that are hard to reach with a live board.
static class StageRegression
{
    public static void Run()
    {
        int n=0;
        void T(bool b){if(!b)throw new Exception($"stage regression {n+1}");n++;}
        T(SurvivalLead.Remaining(0,1800,0,false,-1)==1800);
        T(SurvivalLead.Remaining(1,201,0,false,250)==null);
        T(SurvivalLead.Remaining(1,200,0,false,250)==200);
        T(SurvivalLead.Remaining(1,1,0,false,250)==1);
        T(SurvivalLead.Remaining(1,0,0,false,250)==null);
        T(SurvivalLead.Remaining(9,100,0,true,250)==null);
        T(SurvivalLead.Remaining(9,1,750,true,250)==750);
        T(SurvivalLead.Remaining(9,1,1,true,250)==1);
        var sc=new WaveControl();object board=new();int epoch=1;
        var hits=new List<string>();bool ready=false;
        void Step(int t,int wave,bool run=false,int? lead=null,bool chooser=false,bool intro=false)
            =>sc.Step(board,epoch,run,t,wave,10,c=>{hits.Add("c"+c.Col);return "planted";},lead,chooser,
                op=>{hits.Add(op.Verb);return op.Verb=="recover"&&!ready?"waiting-for-ready":"fired";},intro);
        JsonElement Q(string s)=>JsonSerializer.SerializeToElement(sc.Request(s,()=>new{}));
        string R(string s)=>Q(s).GetProperty("result").GetString();
        string Error(string s)=>Q(s).GetProperty("error").GetString();
        int Id(string s)=>Q(s).GetProperty("id").GetInt32();
        T(Error("stage begin")=="not-choosing");
        Step(0,0,chooser:true,intro:true);
        T(R("stage begin")=="staging");
        T(Error("stage arm")=="empty-stage");
        T(Error("stage add 0 2 card 0 1 2")=="invalid-stage-cleared");
        T(Error("stage arm")=="no-stage");
        T(R("stage begin")=="staging");
        foreach(var a in new[]{"1 -599 card 0 3 1","1 -599 card 1 3 2","1 0 card 2 4 3","2 -599 card 1 3 7","2 -95 card 3 1 4"})
            T(R("stage add "+a)=="staged");
        T(Q("stage arm").GetProperty("ids").GetArrayLength()==5);
        T(Error("stage begin")=="stage-busy");
        T(R("ack 1")=="pending");
        Step(0,0,intro:true);T(R("ack 1")=="pending");
        epoch++; Step(10,0,true,600);
        T(!hits.Any());T(Error("waveop 2 1 -600 card 0 1 1")=="missed-lead");
        Step(11,0,true,599);Step(11,0,true,599);T(hits.SequenceEqual(new[]{"c1","c2"}));
        T(Q("ack 1").GetProperty("observedTick").GetInt32()==11);
        Step(610,1,true);T(R("ack 3")=="planted");T(hits.Last()=="c3");T(R("ack 4")=="pending");
        Step(720,1,true,200);T(R("ack 4")=="missed-lead");T(R("ack 5")=="pending");
        Step(825,1,true,95);T(R("ack 5")=="planted");T(hits.Last()=="c4");
        int rec=Id("waveop 2 2 0 recover 1 2 770");Step(920,2,true);
        T(R($"ack {rec}")=="pending");int rival=Id("nowop 2 920 8 fire 2 1 770");Step(921,2,true);
        T(R($"ack {rival}")=="cob-reservation-unsupported");T(R($"ack {rec}")=="pending");ready=true;Step(922,2,true);
        T(R($"ack {rec}")=="fired");T(Q($"ack {rec}").GetProperty("observedTick").GetInt32()==922);
        int id=Id("waveop 2 3 -95 rawcob 1 3 2 880");Step(922,2,true,96);Step(924,2,true,94);
        T(R($"ack {id}")=="missed-lead");
        int last=Id("nowop 2 924 5 auto 1");epoch++;Step(924,2);
        T(R($"ack {last}")=="cancelled-state-changed");
        Step(0,0,chooser:true,intro:true);T(R("stage begin")=="staging");
        T(R("stage add 1 -599 coffee")=="staged");var abort=Q("stage arm").GetProperty("ids")[0].GetInt32();
        T(R("stage abort")=="aborted");T(R($"ack {abort}")=="cancelled-before-start");
        T(R("stage begin")=="staging");T(R("stage add 1 -599 ice 1 1")=="staged");
        var other=Q("stage arm").GetProperty("ids")[0].GetInt32();board=new object();epoch++;Step(2,0,true,599);
        T(R($"ack {other}")=="cancelled-before-start");
        T(Error("stage begin")=="not-choosing");
        // Explicit raw identity queues may wait concurrently only on different source cells.
        var scoped=new WaveControl();object liveBoard=new();bool charged=false;
        void Tick(int t)=>scoped.Step(liveBoard,10,true,t,1,10,c=>"planted",perform:op=>op.Verb=="rawrecover"&&!charged?"waiting-for-ready":"fired");
        JsonElement SQ(string line)=>JsonSerializer.SerializeToElement(scoped.Request(line,()=>new{}));
        int SID(string line)=>SQ(line).GetProperty("id").GetInt32();
        string ACK(int id)=>SQ($"ack {id}").GetProperty("result").GetString();
        Tick(100);
        int first=SID("nowop 10 100 20 rawrecover 1 3 2 770 1001"),
            second=SID("nowop 10 100 20 rawrecover 5 3 4 880 1002"),
            conflict=SID("nowop 10 100 20 rawcob 1 3 2 770");
        T(SQ("nowop 10 100 20 rawrecover 1 3 2 770").GetProperty("error").GetString()=="invalid-action");
        Tick(101);T(ACK(first)=="pending"&&ACK(second)=="pending"&&ACK(conflict)=="cob-reservation-unsupported");
        charged=true;Tick(102);T(ACK(first)=="fired"&&ACK(second)=="fired");
        T(SQ($"ack {first}").GetProperty("observedTick").GetInt32()==102&&SQ($"ack {second}").GetProperty("observedTick").GetInt32()==102);
        int roof=SID("tickop 10 0 115 rawcobid 1 3 2 900 1001");
        T(SQ("tickop 10 0 102 rawcobid 1 3 2 900 1001").GetProperty("error").GetString()=="tick-out-of-range");
        T(SQ("tickop 10 0 115 shovel 1 1").GetProperty("error").GetString()=="unsupported-tickop");
        Tick(114);T(ACK(roof)=="pending");
        Tick(115);T(ACK(roof)=="fired"&&SQ($"ack {roof}").GetProperty("observedTick").GetInt32()==115);
        int attempts=0;
        JsonElement Exact(string line)=>JsonSerializer.SerializeToElement(scoped.ExactNow(line.Split(' '),c=>"planted",op=>op.Verb=="rawrecover"&&!charged?"waiting-for-ready":"fired",()=>attempts++));
        T(Exact("sync nowop 10 114 card 1 1 1").GetProperty("error").GetString()=="sync-stale-observation");
        T(Exact("sync nowop 9 115 card 1 1 1").GetProperty("error").GetString()=="sync-stale-observation");
        T(Exact("sync nowop 10 115 card 1 1 10").GetProperty("error").GetString()=="invalid-action");
        T(attempts==0);
        var exact=Exact("sync nowop 10 115 card 1 1 1");int ei=exact.GetProperty("id").GetInt32();
        T(exact.GetProperty("scheduledTick").GetInt32()==115&&ACK(ei)=="planted"&&SQ($"ack {ei}").GetProperty("observedTick").GetInt32()==115);
        charged=false;int wait=Exact("sync nowop 10 115 rawrecover 5 3 4 880 1002").GetProperty("id").GetInt32();T(ACK(wait)=="pending");
        int blocked=Exact("sync nowop 10 115 rawcob 5 3 3 880").GetProperty("id").GetInt32();T(ACK(blocked)=="cob-reservation-unsupported");
        charged=true;Tick(116);T(ACK(wait)=="fired"&&SQ($"ack {wait}").GetProperty("observedTick").GetInt32()==116);
        T(attempts==3);
        T(Exact("sync nowop 10 116 coffeeid 5 3 99 1002").GetProperty("error").GetString()=="invalid-action");
        T(Exact("sync nowop 10 116 coffeeid 5 3 14").GetProperty("error").GetString()=="invalid-action");
        T(Exact("sync nowop 10 116 coffeeid 5 3 14 -1").GetProperty("error").GetString()=="invalid-action");
        int coffee=Exact("sync nowop 10 116 coffeeid 5 3 14 1002").GetProperty("id").GetInt32();
        T(ACK(coffee)=="fired"&&SQ($"ack {coffee}").GetProperty("observedTick").GetInt32()==116);
        Console.WriteLine($"PASS committed lead / staging {n} assertions, first/ordinary/flag gates, board cancellation, bounded execution and exact negative ticks.");
    }
}
