using System;
using System.Linq;
using System.Text.Json;
using Lawn;
using Lawn.MachineControl;
class Test {
    static int checks;
    static void A(bool ok){if(!ok)throw new Exception("grid cooldown assertion "+checks);checks++;}
    static GridItem Crater(int row,int col,int cd,bool dead=false)=>new(){mGridY=row,mGridX=col,mGridItemType=GridItemType.Crater,mGridItemCounter=cd,mDead=dead};
    static void Main(){
        var b=new Board();bool[] visible=Enumerable.Repeat(true,9).ToArray();visible[8]=false;
        b.mIceTimer[0]=2990;b.IceCovered[7,0]=true;b.IceCovered[8,0]=true;
        b.mGridItems.Add(Crater(0,7,17000));b.mGridItems.Add(Crater(0,8,16000));b.mGridItems.Add(Crater(1,1,2000,true));
        var t=GridCooldownProjection.Capture(b,6,visible);
        A(t.columns=="111111110"&&t.cells.Length==48);
        A(t.cells.Single(x=>x.row==1&&x.col==8).ice==2990);
        A(t.cells.Single(x=>x.row==1&&x.col==8).crater==17000);
        A(t.cells.Single(x=>x.row==1&&x.col==7).ice==0);
        A(t.cells.Single(x=>x.row==2&&x.col==2).crater==0);
        A(!t.cells.Any(x=>x.col==9));
        b.mGridItems.Add(Crater(0,7,17000));
        A(!GridCooldownProjection.Capture(b,6,visible).cells.Any(x=>x.row==1&&x.col==8));
        b.mGridItems.Add(Crater(1,1,0));
        A(!GridCooldownProjection.Capture(b,6,visible).cells.Any(x=>x.row==2&&x.col==2));
        b.mIceTimer[0]=int.MaxValue;
        A(!GridCooldownProjection.Capture(b,6,visible).cells.Any(x=>x.row==1&&x.col==8));
        b.mIceTimer[2]=-1;
        A(!GridCooldownProjection.Capture(b,6,visible).cells.Any(x=>x.row==3));
        A(GridCooldownProjection.Capture(b,6,new bool[9]).cells.Length==0);
        A(GridCooldownProjection.Capture(b,7,visible).cells.Length==0);
        var app=new LawnApp();app.mBoard=b;
        var frame=new VisibleFrame();
        var j=JsonSerializer.SerializeToElement(frame.Read(app,1,2,19,null));
        A(j.GetProperty("gridCooldown").ValueKind==JsonValueKind.Null);
        var first=JsonSerializer.SerializeToElement(frame.Read(app,1,2,19,null,1,2,includeGrid:true));
        A(first.GetProperty("kind").GetString()=="full"&&first.GetProperty("gridCooldown").GetProperty("columns").GetString()=="111111111");
        app.mBoard.Fog=true;app.mBoard.mBackground=BackgroundType.Num4Fog;
        var hidden=JsonSerializer.SerializeToElement(frame.Read(app,1,2,19,null,1,2,includeGrid:true));
        A(hidden.GetProperty("gridCooldown").GetProperty("cells").GetArrayLength()==0);
        Console.WriteLine($"PASS {checks} native grid cooldown projection / known, unknown, visibility and same-tick request regression assertions");
    }
}
