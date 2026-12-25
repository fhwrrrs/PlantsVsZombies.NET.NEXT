using Sexy;
int checks=0;
void Assert(bool x) { if (!x) throw new Exception(); checks++; }
for(int bits=0;bits<32;bits++){
    var f=(GraphicsFeatures)bits;
    var sr=UnifiedSrMode.Off;
    HashSet<UnifiedSrMode> modes=[];
    do { Assert(modes.Add(sr)); sr=f.NextSr(sr); } while(sr!=UnifiedSrMode.Off);
    foreach(var m in Enum.GetValues<UnifiedSrMode>()){
        Assert(modes.Contains(m)==(m==UnifiedSrMode.Off||(bits & (1<<((int)m-1)))!=0));
        var fg=UnifiedFgMode.Off;
        HashSet<UnifiedFgMode> choices=[];
        do {Assert(choices.Add(fg)); fg=f.NextFg(fg,m);} while(fg!=UnifiedFgMode.Off);
        foreach(var v in Enum.GetValues<UnifiedFgMode>()){
            bool hw=v==UnifiedFgMode.Off||(bits & (1<<(2+(int)v)))!=0;
            bool comp=v==UnifiedFgMode.Off||m==UnifiedSrMode.Off||(m==UnifiedSrMode.Dlss)==(v==UnifiedFgMode.Dlss);
            Assert(choices.Contains(v)==(hw&&comp));
        }
        Assert(f.HasFgChoice(m)==(choices.Count>1));
    }
}
Console.WriteLine($"PASS 32 per-feature combinations, {checks} selection/visibility assertions.");
