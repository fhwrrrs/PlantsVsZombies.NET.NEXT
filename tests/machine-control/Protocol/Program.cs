using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;
using Lawn.MachineControl;

class Check
{
    static int count;
    static void Eq<T>(T actual,T expected)
    {
        count++;
        if(!EqualityComparer<T>.Default.Equals(actual,expected))
            throw new Exception($"#{count}: expected {expected}, got {actual}");
    }
    static void Main()
    {
        var p = new Protocol();
        var b = new object();
        var applied = new List<string>();
        string Apply(Protocol.Input i) { applied.Add($"{i.Verb}/{i.A}/{i.B}"); return "dispatched"; }
        object Ask(string x) => p.Request(x,page=>new {page});
        JsonElement J(string x) => JsonSerializer.SerializeToElement(Ask(x));
        string S(string x,string key) => J(x).GetProperty(key).GetString();
        long Id(string x) => J(x).GetProperty("id").GetInt64();
        string Result(long id) => S($"result {id}","result");
        p.Step(null,false,0,Apply);
        Eq(S("at 0 1 seed 1","error"),"inactive");
        p.Step(b,true,10,Apply);
        Eq(J("state 1").GetProperty("epoch").GetInt32(),1);
        Eq(J("state 1").GetProperty("state").GetProperty("page").GetInt32(),1);
        foreach(var s in new[]{"state -1","state 100000","state 3 2","at -1 12 seed 1","execute script","at 1 17 seed 0","at 1 17 cell 6 10",
                "at 1 17 collect -2","at 1 17 shovel 0","at 1 17 time 30","at 1 17 plant 1 1",
                "at 1 17 key F12","at 1 17 seed 2147483648","at 1 17 seed 1 extra"})
            Eq(J(s).GetProperty("ok").GetBoolean(),false);
        Eq(S("at 2 12 seed 1","error"),"stale-epoch");
        Eq(S("at 1 10 seed 1","error"),"tick-out-of-range");
        Eq(S("at 1 3011 seed 1","error"),"tick-out-of-range");
        var later=Id("at 1 16 shovel"); var first=Id("at 1 12 seed 1"); var second=Id("at 1 12 cell 3 2");
        Eq(Result(first),"pending"); p.Step(b,true,11,Apply); Eq(applied.Count,0);
        p.Step(b,true,12,Apply); Eq(string.Join(";",applied),"seed/1/0;cell/3/2");
        Eq(Result(first),"dispatched"); Eq(Result(second),"dispatched");
        p.Step(b,true,12,Apply); Eq(applied.Count,2);
        p.Step(b,true,18,Apply); Eq(Result(later),"missed-tick");
        var paused=Id("at 1 20 collect 42"); p.Step(b,false,18,Apply); Eq(Result(paused),"cancelled-state-changed");
        p.Step(b,true,18,Apply); Eq(S("at 1 20 shovel","error"),"stale-epoch");
        var replaced=Id("at 3 20 shovel"); p.Step(new object(),true,0,Apply); Eq(Result(replaced),"cancelled-state-changed");
        p.Step(b,true,15,Apply); var rewound=Id("at 5 19 cell 6 9"); p.Step(b,true,3,Apply); Eq(Result(rewound),"cancelled-state-changed");
        for(int i=0;i<64;i++) Id("at 6 5 seed 3");
        Eq(S("at 6 5 seed 4","error"),"queue-full"); p.Disconnect(); p.Step(b,true,5,Apply); Eq(applied.Count,2);
        for(int n=6;n<290;n++){Id($"at 6 {n} shovel");p.Step(b,true,n,Apply);}
        Eq(S($"result {first}","error"),"unknown-id");
        var io=new StdioChannel();
        using var input = new StringReader(new string('a',300)+"\nstate\r\nstate 8\n");
        using var output=new StringWriter();
        output.Write("native-log-without-newline");
        var t=Task.Run(()=>io.Run(input,output)); var until=DateTime.UtcNow.AddSeconds(5);
        while(!t.IsCompleted && DateTime.UtcNow<until) { io.Poll(Ask); Thread.Yield(); }
        Eq(t.IsCompleted,true); Eq(io.Ended,true);
        var lines=output.ToString().Split('\n').Select(l=>l.TrimEnd('\r')).Where(l=>l.Length>0).ToArray();
        Eq(lines.Length,4); Eq(lines[0],"native-log-without-newline");
        lines=lines.Skip(1).ToArray(); Eq(lines.All(l=>l.StartsWith(StdioChannel.Prefix)),true);
        Eq(JsonDocument.Parse(lines[0].Substring(8)).RootElement.GetProperty("error").GetString(),"invalid-line");
        Eq(JsonDocument.Parse(lines[2].Substring(8)).RootElement.GetProperty("state").GetProperty("page").GetInt32(),8);
        Console.WriteLine($"PASS: {count} checks; full queue, FIFO, 284 retention cycles, transport and board lifecycle.");
    }
}
