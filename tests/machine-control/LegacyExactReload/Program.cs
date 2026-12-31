using System;
using Lawn.MachineControl;

var a=new object();var b=new object();int cases=0;
void Assert(bool v){if(!v)throw new Exception("scope case "+(cases+1));++cases;}
var scope=new LegacyRosterScope<object>();
Assert(scope.Allows(a,500,true,3));Assert(!scope.Allows(a,500,true,21));Assert(!scope.Allows(a,500,false,3));
scope.Committed(a,500,3);
Assert(!scope.Allows(a,500,true,3));Assert(!scope.Allows(a,501,true,3));
scope.Observe(a,500,false,false,true);Assert(!scope.Allows(a,501,true,3)); // terminal without W20
scope.Observe(a,500,false,true,false);Assert(!scope.Allows(a,501,true,3)); // W20 alone
scope.Observe(a,500,false,false,true);Assert(scope.Allows(a,501,true,3));
Assert(!scope.Allows(b,501,true,3));Assert(!scope.Allows(a,499,true,3));Assert(!scope.Allows(a,502,true,3));
Assert(!scope.Allows(a,501,false,1));Assert(!scope.Allows(a,501,true,4));Assert(!scope.Allows(a,501,true,2));
scope.Committed(a,501,3);Assert(!scope.Allows(a,502,true,3));scope.Observe(a,501,false,true,true);
Assert(scope.Allows(a,502,true,3));scope.Committed(a,502,3);scope.Observe(a,502,false,true,true);
Assert(!scope.Allows(a,503,true,3));
foreach(bool defeated in new[]{true,false}){
 var other=new LegacyRosterScope<object>();other.Committed(a,500,2);other.Observe(a,500,false,true,true);
 other.Observe(defeated?a:null,500,defeated,false,false);other.Observe(a,501,false,false,false);
 Assert(!other.Allows(a,501,true,2));
}
Console.WriteLine($"{cases} native roster scope checks passed");
