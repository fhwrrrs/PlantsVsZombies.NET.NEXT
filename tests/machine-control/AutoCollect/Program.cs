using System;
using System.Linq;
using System.Text.Json;
using Lawn;
using Lawn.MachineControl;

int checks=0;
void Assert(bool good){checks++;if(!good)throw new Exception("assert "+checks);}
JsonElement Json(object value)=>JsonSerializer.SerializeToElement(value);
long Val(AutoCollect c,string key)=>Json(AutoCollect.Status(c)).GetProperty(key).GetInt64();
string Last(AutoCollect c,string key)=>Json(AutoCollect.Status(c)).GetProperty("last").GetProperty(key).GetString();
var a=new LawnApp();var c=new AutoCollect();int callbacks=0,id=0;
Coin Drop(CoinType type)=>new Coin{mType=type,ControlId=++id};
var sun=Drop(CoinType.Sun);a.mBoard.mCoins.Add(sun);
string Click(LawnApp app,Coin coin){callbacks++;coin.mIsBeingCollected=true;return "collected";}
void Step(int tick,bool active=true,bool busy=false,Func<LawnApp,Coin,string> cb=null){a.mWidgetManager.mUpdateCnt=tick;c.Step(a,2,tick,active,busy,cb??Click);}
Assert(!Json(AutoCollect.Status(null)).GetProperty("enabled").GetBoolean());
Assert(Json(AutoCollect.Status(null)).GetProperty("mask").GetInt32()==63);
Step(1);Assert(callbacks==0&&Val(c,"scans")==0);
c.Configure(1,1,0);Step(2);Assert(callbacks==0&&Val(c,"scans")==0);
foreach(var bad in new[]{"autocollect config 2 1 63","autocollect config 1 0 63","autocollect config 1 3001 63","autocollect config 1 1 64","autocollect config 1 -1 63","autocollect config 1 1"})
    Assert(!AutoCollect.Parse(bad.Split(' '),out _,out _,out _));
Assert(AutoCollect.Parse("autocollect config 1 7 63".Split(' '),out int e,out int i,out int m)&&e==1&&i==7&&m==63);
c.Configure(1,3,63);
Step(3,false);Step(4,true,true);Step(4);Assert(callbacks==0&&Val(c,"skippedBusy")==0);
a.mBoard.mCursorObject.mCursorType=CursorType.Busy;Step(5);
a.mBoard.mCursorObject.mCursorType=CursorType.Normal;a.mWidgetManager.mActualDownButtons=1;Step(6);
a.mWidgetManager.mActualDownButtons=0;a.mWidgetManager.mDownButtons=1;Step(7);
a.mWidgetManager.mDownButtons=0;a.mWidgetManager.mLastDownWidget=new object();Step(8);
a.mWidgetManager.mLastDownWidget=null;a.mWidgetManager.mLastInputUpdateCnt=9;Step(9);
a.mTodCheatKeys=true;Step(10);a.mTodCheatKeys=false;
Assert(callbacks==0&&Val(c,"skippedBusy")==2&&Val(c,"scans")==0);
Step(11);Step(11);Step(12);Step(13);Assert(callbacks==1&&Val(c,"scans")==1&&Val(c,"collected")==1&&Last(c,"kind")=="Sun");
var silver=Drop(CoinType.Silver);a.mBoard.mCoins.Add(silver);Step(15);Assert(callbacks==2&&Val(c,"scans")==2);
c.Configure(1,1,1<<1);var gold=Drop(CoinType.Gold);var sun2=Drop(CoinType.Sun);
a.mBoard.mCoins.Add(sun2);a.mBoard.mCoins.Add(gold);Step(16);
Assert(!sun2.mIsBeingCollected&&gold.mIsBeingCollected&&Val(c,"collected")==3);
for(int t=0;t<11;t++){var type=(CoinType)t;var drop=Drop(type);for(int mask=0;mask<64;mask++)
    Assert(AutoCollect.Eligible(drop,mask)==(t>=1&&t<=6&&(mask&(1<<(t-1)))!=0));}
Assert(AutoCollect.OriginalType(CoinType.PresentPlant)==17&&AutoCollect.OriginalType(CoinType.Chocolate)==23);
Assert(AutoCollect.Valid(1,10,AutoCollect.OrdinaryMask)&&!AutoCollect.Valid(1,10,1<<15));
c.Configure(1,1,63);a.mBoard=new Board();a.mWidgetManager.mLastInputUpdateCnt=-1;
var dead=Drop(CoinType.Sun);dead.mDead=true;a.mBoard.mCoins.Add(dead);
var hidden=Drop(CoinType.Sun);hidden.mVisible=false;a.mBoard.mCoins.Add(hidden);
var picked=Drop(CoinType.Sun);picked.mIsBeingCollected=true;a.mBoard.mCoins.Add(picked);
var award=Drop(CoinType.Reward);a.mBoard.mCoins.Add(award);
var off=Drop(CoinType.Sun);off.mPosX=999;a.mBoard.mCoins.Add(off);
var nan=Drop(CoinType.Sun);nan.mPosY=float.NaN;a.mBoard.mCoins.Add(nan);
Step(1);Assert(callbacks==3&&Val(c,"collected")==3);
a.mBoard.mCoins.Clear();
for(int n=0;n<12;n++)a.mBoard.mCoins.Add(Drop(CoinType.Sun));
long before=Val(c,"attempted");Step(2,cb:(_,_)=>"occluded");
Assert(Val(c,"attempted")==before+1&&Val(c,"collected")==3);
before=Val(c,"attempted");Step(3,cb:(_,_)=>"collect-unconfirmed");
Assert(Val(c,"attempted")==before+1&&Val(c,"collected")==3);
for(int t=4;t<=43;t++){a.mBoard.mCoins.Add(Drop((CoinType)(1+t%6)));Step(t);}
var status=Json(AutoCollect.Status(c));Assert(status.GetProperty("receipts").GetArrayLength()==32);
Assert(status.GetProperty("collected").GetInt64()==43);
Assert(status.GetProperty("byType").EnumerateObject().Sum(x=>x.Value.GetInt64())==43);
long oldScans=Val(c,"scans");c.Configure(0,1,63);Step(44);Assert(Val(c,"scans")==oldScans);
c.Configure(1,1,63);Step(45,false);Assert(Val(c,"scans")==oldScans);

// A redacted candidate must never leave a receipt (including failed hit tests)
a.mBoard=new Board();var occludedSun=Drop(CoinType.Sun);var visibleGold=Drop(CoinType.Gold);
a.mBoard.mCoins.Add(occludedSun);a.mBoard.mCoins.Add(visibleGold);
before=Val(c,"attempted");c.Step(a,2,1,true,false,Click,(_,_)=>d=>!ReferenceEquals(d,occludedSun));
Assert(Val(c,"attempted")==before+1&&visibleGold.mIsBeingCollected&&!occludedSun.mIsBeingCollected);

// An occluded first visible sun or above-lawn candidate must not starve
// other ordinary visible drops. A true refusal remains a real refusal.
var fair=new AutoCollect();fair.Configure(1,10,63);
var fa=new LawnApp();var first=Drop(CoinType.Sun);var second=Drop(CoinType.Sun);
var money=Drop(CoinType.Gold);var special=Drop(CoinType.Reward);
var tooHigh=Drop(CoinType.Sun);tooHigh.mPosY=69;
var hidden2=Drop(CoinType.Sun);
fa.mBoard.mCoins.AddRange(new[]{tooHigh,hidden2,first,second,money,special});
var marks=new System.Collections.Generic.List<int>();
bool blocked=true;
string VisibleHit(LawnApp app,Coin coin){
    marks.Add(coin.ControlId);
    if(ReferenceEquals(coin,first)&&blocked)return "occluded";
    coin.mIsBeingCollected=true;return "collected";
}
void FairStep(int t,long epoch=13,bool busy=false){
    fa.mWidgetManager.mUpdateCnt=t;
    fair.Step(fa,epoch,t,true,busy,VisibleHit,(_,_)=>d=>!ReferenceEquals(d,hidden2));
}
FairStep(10);FairStep(10);Assert(marks.SequenceEqual(new[]{first.ControlId}));
FairStep(20);Assert(second.mIsBeingCollected&&!first.mIsBeingCollected);
FairStep(30);Assert(money.mIsBeingCollected&&!special.mIsBeingCollected);
FairStep(40);FairStep(50);Assert(marks.Count==3);
blocked=false;FairStep(60);Assert(first.mIsBeingCollected&&marks.Count==4&&marks.Last()==first.ControlId);
Assert(!tooHigh.mIsBeingCollected&&!hidden2.mIsBeingCollected&&!special.mIsBeingCollected);
var fstats=Json(AutoCollect.Status(fair));Assert(fstats.GetProperty("attempted").GetInt64()==4&&fstats.GetProperty("collected").GetInt64()==3);
// All visible ordinary objects remain truly blocked: at most one click per
// scan and no hot-loop on the first ID. One object returns after expiry.
fa.mBoard=new Board();first=Drop(CoinType.Sun);second=Drop(CoinType.Sun);
fa.mBoard.mCoins.AddRange(new[]{first,second});marks.Clear();blocked=true;
string AllBlocked(LawnApp app,Coin coin){marks.Add(coin.ControlId);return "occluded";}
for(int t=10;t<=60;++t){
    fa.mWidgetManager.mUpdateCnt=t;fair.Step(fa,14,t,true,false,AllBlocked);
    fair.Step(fa,14,t,true,false,AllBlocked);
}
Assert(marks.SequenceEqual(new[]{first.ControlId,second.ControlId,first.ControlId}));
Assert(!first.mIsBeingCollected&&!second.mIsBeingCollected);
// Epoch/settings change must reset the backoff; ordinary manual priority remains.
marks.Clear();fa.mWidgetManager.mUpdateCnt=70;
fair.Step(fa,15,70,true,true,AllBlocked);Assert(marks.Count==0);
fa.mWidgetManager.mUpdateCnt=80;fair.Step(fa,15,80,true,false,AllBlocked);Assert(marks.SequenceEqual(new[]{first.ControlId}));
fair.Configure(1,10,1<<3);fa.mWidgetManager.mUpdateCnt=90;
fair.Step(fa,15,90,true,false,AllBlocked);Assert(marks.SequenceEqual(new[]{first.ControlId,first.ControlId}));
fa.mBoard=new Board();fa.mBoard.mCoins.Add(first);fa.mWidgetManager.mUpdateCnt=100;
fair.Step(fa,15,100,true,false,AllBlocked);Assert(marks.Count==3&&marks.Last()==first.ControlId);

// Dense retry cycle must not starve a sixth actually reachable sun or
// a normal lower-priority item. All callbacks remain one per scan.
var dense=new AutoCollect();dense.Configure(1,10,63);
var da=new LawnApp();
var blockedFive=Enumerable.Range(0,5).Select(_=>Drop(CoinType.Sun)).ToArray();
var clearSixth=Drop(CoinType.Sun);var clearMoney=Drop(CoinType.Silver);
da.mBoard.mCoins.AddRange(blockedFive.Append(clearSixth).Append(clearMoney));
var attemptedDense=new System.Collections.Generic.List<(int tick,int id)>();
for(int t=10;t<=200;t+=10){
    da.mWidgetManager.mUpdateCnt=t;
    dense.Step(da,30,t,true,false,(_,coin)=>{
        attemptedDense.Add((t,coin.ControlId));
        if(blockedFive.Contains(coin))return "occluded";
        coin.mIsBeingCollected=true;return "collected";
    });
}
Assert(clearSixth.mIsBeingCollected&&clearMoney.mIsBeingCollected);
Assert(attemptedDense.GroupBy(x=>x.tick).All(x=>x.Count()==1));
Assert(blockedFive.All(x=>!x.mIsBeingCollected));
Assert(attemptedDense.First(x=>x.id==clearSixth.ControlId).tick<=80);
Assert(attemptedDense.First(x=>x.id==clearMoney.ControlId).tick<=90);

// A continuous stream of never-tried suns cannot starve an expired
// retry that has in fact become reachable.
var stream=new AutoCollect();stream.Configure(1,10,63);
var sa=new LawnApp();var old=Drop(CoinType.Sun);sa.mBoard.mCoins.Add(old);
int oldRecovered=-1;bool oldBlocked=true;
for(int t=10;t<=150;t+=10){
    sa.mWidgetManager.mUpdateCnt=t;
    if(t>10)sa.mBoard.mCoins.Add(Drop(CoinType.Sun));
    if(t>=60)oldBlocked=false;
    stream.Step(sa,31,t,true,false,(_,coin)=>{
        if(ReferenceEquals(coin,old)&&oldBlocked)return "occluded";
        if(ReferenceEquals(coin,old))oldRecovered=t;
        coin.mIsBeingCollected=true;return "collected";
    });
}
Assert(oldRecovered>=60&&oldRecovered<=100&&old.mIsBeingCollected);

// The history holds at most unresolved failed objects present in the
// actual current board, not every ID ever seen (identity, not numeric ID).
int HistoryCount(AutoCollect x)=>((System.Collections.IDictionary)
    typeof(AutoCollect).GetField("retryHistory",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic).GetValue(x)).Count;
var bounded=new AutoCollect();bounded.Configure(1,10,63);var ba=new LawnApp();
for(int t=10;t<=1000;t+=10){
    ba.mBoard.mCoins.Clear();var next=Drop(CoinType.Sun);
    next.ControlId=777;ba.mBoard.mCoins.Add(next);ba.mWidgetManager.mUpdateCnt=t;
    int hits=0;bounded.Step(ba,32,t,true,false,(_,coin)=>{hits++;return "occluded";});
    Assert(hits==1&&HistoryCount(bounded)==1);
}
ba.mBoard.mCoins.Clear();ba.mWidgetManager.mUpdateCnt=1010;
bounded.Step(ba,32,1010,true,false,(_,_)=>"occluded");Assert(HistoryCount(bounded)==0);
var previousRound=Drop(CoinType.Sun);ba.mBoard.mCoins.Add(previousRound);
ba.mWidgetManager.mUpdateCnt=1020;bounded.Step(ba,32,1020,true,false,(_,_)=>"occluded");
Assert(HistoryCount(bounded)==1);
ba.mWidgetManager.mUpdateCnt=1030;bounded.Step(ba,33,1030,true,false,Click);
Assert(previousRound.mIsBeingCollected&&HistoryCount(bounded)==0);

// Shared WaveControl parser + scheduling rejection hook: configuration runs at
// the queued tick and the hook marks any due failed/recover attempt before
// dispatch, including unsupported competing reservation.
var w=new WaveControl();object b=new();int due=0,applied=0;
void W(int t)=>w.Step(b,5,true,t,0,20,_=>"failed",perform:op=>{
    applied++;if(op.Verb=="recover")return "waiting-for-ready";
    if(op.Verb=="collectcfg"){Assert(op.Args.SequenceEqual(new[]{0,7,12}));return "configured";}return "failed";
},attempt:()=>due++);
JsonElement Ask(string line)=>Json(w.Request(line,()=>new{}));
W(10);Assert(Ask("capabilities").GetProperty("capabilities").EnumerateArray().Any(x=>x.GetString()=="autocollect"));
Assert(!Ask("nowop 5 10 1 collectcfg 1 0 63").GetProperty("ok").GetBoolean());
Assert(!Ask("nowop 5 10 1 collectcfg 1 1 64").GetProperty("ok").GetBoolean());
var configId=Ask("nowop 5 10 1 collectcfg 0 7 12").GetProperty("id").GetInt64();
var recovery=Ask("nowop 5 10 1 recover 1 2 700").GetProperty("id").GetInt64();
var conflict=Ask("nowop 5 10 1 fire 1 2 700").GetProperty("id").GetInt64();
W(11);Assert(applied==2&&due==3);Assert(Ask($"ack {configId}").GetProperty("result").GetString()=="configured");
Assert(Ask($"ack {recovery}").GetProperty("result").GetString()=="pending");
Assert(Ask($"ack {conflict}").GetProperty("result").GetString()=="cob-reservation-unsupported");
W(12);Assert(due==4&&applied==3);
Console.WriteLine($"PASS AutoCollect {checks} config/mask, no-scan, busy, current-tick, cadence, receipt and queued attempt assertions.");
