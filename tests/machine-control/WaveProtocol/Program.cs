using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using Lawn.MachineControl;

var w=new WaveControl(); var b=new object(); var clicked=new List<int>(); int checks=0;
void Ok(bool check){checks++;if(!check)throw new Exception("check "+checks);}
JsonElement Ask(string s)=>JsonSerializer.SerializeToElement(w.Request(s,()=>new{plants=new[]{1,2,3}}));
string Value(string q,string key)=>Ask(q).GetProperty(key).GetString();
long Id(string q)=>Ask(q).GetProperty("id").GetInt64();
void Step(int t,int n=0,int epoch=3,bool active=true)=>w.Step(b,epoch,active,t,n,20,c=>{clicked.Add(c.Col);return "planted";});
Step(10);
Ok(Ask("capabilities").GetProperty("protocol").GetInt32()==2);
Ok(Ask("snapshot").GetProperty("state").GetProperty("plants").GetArrayLength()==3);
Ok(Value("wavecard 2 1 0 0 3 3","error")=="stale-epoch");
foreach(var s in new[]{"nowcard 3 99 10 0 3 3","nowcard 3 0 2 0 3 3","nowcard 3 10 9000 0 3 3","tickcard 3 0 10 0 3 2","tickcard 3 0 3020 0 3 2","wavecard 3 21 0 0 3 3","wavecard 3 1 -1 0 3 3","wavecard 3 1 0 100 3 3","wavecard 3 1 0 0 3 10","wavecard 3 1 0 0 7 3","snapshot extra","shell"}) Ok(!Ask(s).GetProperty("ok").GetBoolean());
var a=Id("nowcard 3 9 10 0 3 2"); var c1=Id("wavecard 3 1 0 0 3 3"); var c2=Id("wavecard 3 1 0 0 3 4"); var later=Id("wavecard 3 1 30 0 3 5");
Step(11);Ok(Value($"ack {a}","result")=="planted");Ok(clicked.SequenceEqual(new[]{2}));
Step(12,1);Step(12,1);Ok(clicked.SequenceEqual(new[]{2,3,4}));Ok(Ask($"ack {c1}").GetProperty("observedTick").GetInt32()==12);Ok(Value($"ack {c2}","result")=="planted");
Step(13,1);Ok(Value("wavecard 3 1 1 0 3 3","error")=="wave-time-unavailable");
Step(19,2);Step(42,2);Ok(Ask($"ack {later}").GetProperty("observedTick").GetInt32()==42);Ok(clicked.Last()==5);
var miss=Id("tickcard 3 0 45 0 3 4");Step(47,2);Ok(Value($"ack {miss}","result")=="missed-time");
var cancelled=Id("wavecard 3 3 2 0 3 6");Step(47,2,4,false);Ok(Value($"ack {cancelled}","result")=="cancelled-state-changed");
Step(48,2,5);Ok(Value("wavecard 5 2 10 0 3 5","error")=="wave-time-unavailable"); // no forged resume anchor
for(int i=0;i<256;i++)Id("wavecard 5 4 40 0 3 6");Ok(Value("wavecard 5 4 40 0 3 6","error")=="queue-full");
Step(49,2,6,false);Ok(Value($"ack {a}","error")=="unknown-id");Ok(Ask("events 0").GetProperty("events").GetArrayLength()>=4);
for(int i=7;i<80;i++) Step(50,2,i,false);
Ok(Value("events 0","error")=="resnapshot-required");Ok(Value("events 8888","error")=="resnapshot-required");
Console.WriteLine($"PASS WaveControl {checks} assertions including FIFO, epochs, TTL, receipt eviction, overflow, pause and crossing a second wave.");
StageRegression.Run();

// Phase6 ordinary alternatives are one game-thread operation, not multiple
// attempts; malformed or repeated coordinates never enter the queue.
var alternatives=new WaveControl();var b2=new object();int performed=0;
void Advance(int n)=>alternatives.Step(b2,44,true,n,0,20,
    _=>throw new Exception("cardany must not expand to independent clicks"),perform:op=>{
        if(op.Verb!="cardany"||!op.Args.SequenceEqual(new[]{101,3,5,1,6}))throw new Exception("ordered list changed");
        performed++;return "planted";
    });
JsonElement AlternativeAsk(string s)=>JsonSerializer.SerializeToElement(alternatives.Request(s,()=>new{}));
Advance(30);
Ok(AlternativeAsk("capabilities").GetProperty("capabilities").EnumerateArray().Any(x=>x.GetString()=="card.alternatives"));
foreach(string invalid in new[]{"nowop 44 30 32 cardany 0 1 1 1 1","nowop 44 30 32 cardany 88 1 1",
    "nowop 44 30 32 cardany 0 7 1","nowop 44 30 32 cardany 0 1","nowop 44 30 32 cardany 0 "+
    string.Join(" ",Enumerable.Range(0,25).SelectMany(i=>new[]{1+i/9,1+i%9}))})
    Ok(!AlternativeAsk(invalid).GetProperty("ok").GetBoolean());
long altid=AlternativeAsk("nowop 44 30 32 cardany 101 3 5 1 6").GetProperty("id").GetInt64();
Advance(31);Advance(31);Ok(performed==1);
Ok(AlternativeAsk($"ack {altid}").GetProperty("result").GetString()=="planted");
Console.WriteLine("PASS WaveControl atomic single cardany and strict bounds");
