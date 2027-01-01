using System;
using Lawn.MachineControl;

internal static class ScopeTests
{
    static int checks;
    static void Need(bool b,string s){if(!b)throw new Exception(s);checks++;}
    static void Main(string[] args)
    {
        int I=AuthorOptimizationScope.Improve,A=AuthorOptimizationScope.Accelerate;
        object b=new(),other=new();
        var none=new AuthorOptimizationScope(0);
        Need(!none.TrySet(b,1,99,I,true,false,true,true)&&none.Enabled==0,"unsupported");
        var only=new AuthorOptimizationScope(I);
        Need(!only.TrySet(b,1,99,I|A,true,false,true,true)&&only.Enabled==0,"partial feature cannot claim full");
        var s=new AuthorOptimizationScope(I|A);
        Need(s.TrySet(b,1,99,I|A,true,false,true,true),"isolated native chooser");
        Need(s.Has(b,1,99,I,true,true)&&s.Has(b,1,99,A,true,true),"requested scope");
        Need(!s.Has(other,1,99,A,true,true)&&!s.Has(b,1,99,A,false,true)&&!s.Has(b,1,99,A,true,false),"no authority outside board");
        Need(s.Observe(b,2,99,false,true,true,true),"native first active epoch");
        Need(s.Has(b,2,99,I,true,true)&&!s.Has(b,1,99,I,true,true),"epoch bound");
        Need(s.Observe(b,2,99,false,true,true,true),"same active board");
        Need(!s.Observe(b,3,99,false,true,true,true)&&s.Enabled==0,"epoch change clears");
        Need(s.TrySet(b,4,99,I,true,false,true,true)&&!s.Observe(other,5,99,false,true,true,true),"board replaced clears");
        Need(s.TrySet(b,6,99,I,true,false,true,true)&&!s.Observe(b,7,100,false,true,true,true),"stage changed clears");
        Need(s.TrySet(b,7,99,I,true,false,true,true)&&!s.Observe(b,9,99,false,true,true,true),"skip epoch clears");
        Need(s.TrySet(b,9,99,I,false,true,true,true)&&!s.Observe(b,9,99,true,false,true,true),"active exit clears");
        Need(s.TrySet(b,9,99,I,false,true,true,true)&&!s.Observe(b,9,99,false,true,true,false),"lease revocation clears");
        Need(s.TrySet(b,9,99,I,false,true,true,true)&&!s.Observe(b,9,99,false,true,false,true),"authority revoked clears");
        Need(s.TrySet(b,9,99,I,false,true,true,true)&&s.TrySet(b,9,99,0,false,true,true,true)&&s.Enabled==0,"explicit off");
        Need(!s.TrySet(b,9,99,I,true,false,false,true),"no ordinary grant");
        Need(s.TrySet(b,10,99,A,false,true,true,true),"fresh authorized lease");
        s.Clear();Need(s.Enabled==0&&!s.Has(b,10,99,A,true,true),"disconnect restores default");
        // Pure diagnostic process: emulate the actual managed cwd used by
        // the reviewed local launcher; no game, resource loader, or system locale.
        string cwd=Environment.CurrentDirectory;
        try{
            if(args.Length!=0)Need(args.Length==2,"provide two actual cwd roots or no arguments for scope-only checks");
            foreach(var root in args){
                Environment.CurrentDirectory=System.IO.Path.GetFullPath(root);
                var policy=NativeLocalePerformanceAdmission.InspectActualGameContent();
                Need(policy.Allowed&&policy.Files==567&&policy.ManifestPathValues==533&&policy.PathDigest==NativeLocalePerformanceAdmission.ReviewedDigest,"actual Content root source");
            }
            Environment.CurrentDirectory=AppContext.BaseDirectory;
            Need(!NativeLocalePerformanceAdmission.InspectActualGameContent().Allowed,"missing Content denied");
        }
        finally{Environment.CurrentDirectory=cwd;}
        Console.WriteLine($"scope checks={checks}; all requested offline checks passed; no game launched");
    }
}
