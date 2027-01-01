using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;
using System.Text.Json;
using Lawn.MachineControl;
using Owner= Lawn.MachineControl.DelayedAshScope.Owner;
using Card= Lawn.MachineControl.DelayedAshScope.Card;

static class Program {
 static void Need(bool b){if(!b)throw new Exception("assertion");}
 static void ExpectRefuse(string name,Action a){try{a();throw new Exception("unexpected success "+name);}catch(InvalidOperationException){Console.WriteLine(JsonSerializer.Serialize(new{test=name,refused=true}));}}
 static Assembly asm; static Type plant,bridge;
 static BindingFlags flags=BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic;
 static FieldInfo Field(Type t,string n){for(;t!=null;t=t.BaseType){var f=t.GetField(n,flags|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new Exception("missing field "+n);}
 static object New(int id,int cd,int row=1,int col=9){
   var p=RuntimeHelpers.GetUninitializedObject(plant);
   void Set(string n,object x)=>Field(plant,n).SetValue(p,x);
   void E(string n,string v)=>Set(n,Enum.Parse(Field(plant,n).FieldType,v));
   Set("id",id);Set("mRow",row-1);Set("mPlantCol",col-1);
   Set("mSeedType",Enum.ToObject(Field(plant,"mSeedType").FieldType,14));E("mState","Doingspecial");E("mOnBungeeState","NotOnBungee");
   Set("mPlantHealth",300);Set("mVisible",true);Set("mDoSpecialCountdown",cd);return p;
 }
 static int CD(object p)=>(int)Field(plant,"mDoSpecialCountdown").GetValue(p);
 static int Correct(object p,int id){
   try{return (int)bridge.GetMethod("CorrectOriginalDelayedAshPlant",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,new object[]{p,id,14});}
   catch(TargetInvocationException ex)when(ex.InnerException is InvalidOperationException){throw ex.InnerException;}
 }
 static Owner O(int id,int cd,int row=1,int col=9,bool state=true,bool eligible=true)=>new Owner(id,14,row,col,state,eligible,cd);
 static DelayedAshScope Scope(){
   var scope=new DelayedAshScope();scope.Begin(2);scope.Observe(new Card(2,1000,14,1,9,2251));
   Need(scope.Register(2,1058,14,1,9,2251,1158,new[]{O(2251,42)})==1000);
   return scope;
 }
 static void Main(string[] args){
   var game=Path.GetFullPath(args[0]);
   AssemblyLoadContext.Default.Resolving+=(ctx,name)=>File.Exists(Path.Combine(game,name.Name+".dll"))?ctx.LoadFromAssemblyPath(Path.Combine(game,name.Name+".dll")):null;
   asm=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(game,"Lawn.dll"));
   plant=asm.GetType("Lawn.Plant",true);bridge=asm.GetType("Lawn.MachineControl.GameBridge",true);
   var s=Scope();var empty=Array.Empty<Owner>();
   Need(s.Inspect(2,1148,14,1,9,2251,1158,empty).Status=="no-candidate");
   Need(s.Apply(2,1148,14,1,9,2251,1158,empty,-1,-1,-1,_=>false,_=>throw new Exception("no write")).Status=="no-candidate");
   Console.WriteLine("{\"test\":\"natural-gone-after-58-delay\",\"writes\":0}");
   ExpectRefuse("replayed-resolution",()=>s.Apply(2,1148,14,1,9,2251,1158,empty,-1,-1,-1,_=>false,_=>10));
   foreach(int cd in new[]{6,7,10,13,14}){
     s=Scope();s.Observe(new Card(2,1058,14,2,9,2252));var p=New(2252,cd,2);var other=New(2253,10,3);
     // Actual first candidate is a different independently observed card; do not borrow source identity.
     var ordered=new[]{O(2252,cd,2),O(2253,10,3)};var inspect=s.Inspect(2,1148,14,1,9,2251,1158,ordered);
     int writes=0;
     var result=s.Apply(2,1148,14,1,9,2251,1158,ordered,2252,1058,cd,_=>false,id=>{++writes;return Correct(p,id);});
     Need(result.Status==(cd>=7&&cd<=13?"corrected":"outside-tolerance"));
     Need(CD(p)==(cd>=7&&cd<=13?10:cd)&&CD(other)==10&&writes==(cd>=7&&cd<=13?1:0));
     Console.WriteLine(JsonSerializer.Serialize(new{test="independent-first",cd,selected=result.Id,result.Status,result.Before,result.After,writes,actualPlantCountdown=CD(p)}));
   }
   s=Scope();s.Observe(new Card(2,1058,14,2,9,2252));var own=new[]{O(2252,10,2)};
   ExpectRefuse("wrong-selected-id",()=>s.Apply(2,1148,14,1,9,2251,1158,own,2251,1058,10,_=>false,_=>throw new Exception("unsafe write")));
   ExpectRefuse("wrong-proof-age",()=>s.Apply(2,1148,14,1,9,2251,1158,own,2252,1000,10,_=>false,_=>throw new Exception("unsafe write")));
   ExpectRefuse("normal-reservation-conflict",()=>s.Apply(2,1148,14,1,9,2251,1158,own,2252,1058,10,_=>true,_=>throw new Exception("unsafe write")));
   ExpectRefuse("early",()=>s.Inspect(2,1147,14,1,9,2251,1158,own));
   ExpectRefuse("late",()=>s.Inspect(2,1149,14,1,9,2251,1158,own));
   ExpectRefuse("cross-epoch",()=>s.Inspect(3,1148,14,1,9,2251,1158,own));
   ExpectRefuse("other-without-own-card",()=>s.Inspect(2,1148,14,1,9,2251,1158,new[]{O(2253,10,3)}));
   ExpectRefuse("duplicate-registration",()=>s.Register(2,1058,14,1,9,2251,1158,new[]{O(2251,42)}));
   ExpectRefuse("ineligible-actual-plant",()=>Correct(New(2251,14),2251));
   ExpectRefuse("wrong-actual-plant",()=>Correct(New(2251,7),2252));
   var live=new Dictionary<int,DelayedAshSlotOrder.Current>();var journal=new List<JsonElement>();
   if(args.Length==1){
     var ee=new[]{JsonSerializer.SerializeToElement(new{seq=1,kind="origin",count=0}),
       JsonSerializer.SerializeToElement(new{seq=2,kind="allocated",count=1,group=0,id=2178,row=0,col=8,type=17,dead=false,squished=false,hp=300}),
       JsonSerializer.SerializeToElement(new{seq=3,kind="allocated",count=2,group=0,id=2251,row=0,col=8,type=14,dead=false,squished=false,hp=300})};
     var cur=new[]{new DelayedAshSlotOrder.Current(2178,0,8,17,false,false),new DelayedAshSlotOrder.Current(2251,0,8,14,false,false)};
     Need(DelayedAshSlotOrder.Replay(ee,cur).SequenceEqual(new[]{2178,2251}));
     ExpectRefuse("tampered-current-membership",()=>DelayedAshSlotOrder.Replay(ee,cur.Skip(1)));
     Console.WriteLine(JsonSerializer.Serialize(new{test="first-party-slot-order",passed=true}));
   }else{
   foreach(var line in File.ReadLines(args[1])){
     var j=JsonDocument.Parse(line).RootElement;
     if(j.GetProperty("kind").GetString()!="fixture-SLOT_EVENT")continue;
     var e=j.GetProperty("data").Clone();journal.Add(e);string kind=e.GetProperty("kind").GetString();
     if(kind=="allocated"||kind=="dead"||kind=="squished"){
       int id=e.GetProperty("id").GetInt32();
       live[id]=new(id,e.GetProperty("row").GetInt32(),e.GetProperty("col").GetInt32(),e.GetProperty("type").GetInt32(),e.GetProperty("dead").GetBoolean(),e.GetProperty("squished").GetBoolean());
     }else if(kind=="release")live.Remove(e.GetProperty("id").GetInt32());
     int seq=e.GetProperty("seq").GetInt32();
     if(seq is 295 or 299){
       var ordered=DelayedAshSlotOrder.Replay(journal,live.Values);
       var pair=ordered.Where(id=>live[id].Row==0&&live[id].Col==8).ToArray();
       Need(pair.SequenceEqual(seq==295?new[]{2178,2251}:new[]{2251}));
       Console.WriteLine(JsonSerializer.Serialize(new{test="actual-V7-native-slot-order",seq,pair}));
       ExpectRefuse("tampered-current-membership",()=>DelayedAshSlotOrder.Replay(journal,live.Values.Skip(1)));
     }
   }
   }
   Console.WriteLine("{\"allPassed\":true}");
 }
}