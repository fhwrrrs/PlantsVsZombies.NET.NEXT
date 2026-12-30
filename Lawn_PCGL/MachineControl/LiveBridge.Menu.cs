#if PVZ_MACHINE_CONTROL
using System;
using System.Collections.Generic;
using Sexy;

namespace Lawn.MachineControl;

internal sealed partial class LiveBridge
{
    private sealed record MenuChoice(int id, string label, bool enabled, string reason);
    private readonly List<MenuChoice> menuView = new();
    private sealed record Target(int Id,string Label,Widget Owner,int X,int Y,string Reason="",Action Navigate=null);
    private static bool Hit(LawnApp a, Widget w,int x,int y) =>
        w != null && w.mVisible && !w.mDisabled && x>=0&&y>=0&&x<a.mWidth&&y<a.mHeight&&
        ReferenceEquals(a.mWidgetManager.GetWidgetAt(x,y),w);
    private static Target Button(int id,string label,Widget w,string blocker="")
    {
        if(w==null||!w.mVisible)return new(id,label,null,0,0,"hidden");
        var p=w.GetAbsPos();
        return new(id,label,w,(int)p.x+w.mWidth/2,(int)p.y+w.mHeight/2,
            blocker!=""?blocker:w.mDisabled?"disabled":"");
    }
    private static Target Drawn(int id,string label,Widget owner,GameButton b)
    {
        if(b==null||b.mBtnNoDraw||b.mDisabled)return new(id,label,null,0,0,"hidden-or-disabled");
        var p=owner.GetAbsPos();
        return new(id,label,owner,(int)p.x+b.mX+b.mWidth/2,(int)p.y+b.mY+b.mHeight/2);
    }
    private static Target Card(int id,string label,ScrollWidget scroll,Widget child,int x,int y,string blocked="")
    {
        if(child==null||scroll==null||!child.mVisible||child.mDisabled)return new(id,label,null,0,0,blocked!=""?blocked:"hidden-or-disabled");
        var p=child.GetAbsPos();var s=scroll.GetAbsPos();int cx=(int)p.x+x,cy=(int)p.y+y;
        return new(id,label,scroll,cx,cy,blocked!=""?blocked:
            !scroll.ControlHitChild(child,cx-(int)s.x,cy-(int)s.y)?"offscreen-or-covered":"");
    }
    private static string MenuPhase(LawnApp a)
    {
        if(!SafeMode(a))return "";
        if(a.GetDialogCount()==1 && a.GetDialog(2) is NewOptionsDialog)return "options";
        if(a.GetDialogCount()==1 && a.GetDialog(17) is GameOverDialog)return "lost";
        if(a.GetDialogCount()!=0)return "";
        if(a.mGameSelector!=null&&a.mGameScene==GameScenes.Menu&&a.mPlayerInfo!=null)
            return a.mGameSelector.ControlMainReady?"menu":a.mGameSelector.ControlMoreWaysReady?"more-ways":"menu-transition";
        if(a.mGameScene==GameScenes.Challenge&&a.mChallengeScreen!=null)return "challenge-select";
        if(a.mGameScene==GameScenes.Award&&a.mAwardScreen!=null)return "award";
        return "";
    }
    private static IEnumerable<Target> Targets(LawnApp a,string phase)
    {
        var g=a.mGameSelector;
        if(phase=="menu"){
            yield return Button(932,"冒险模式",g.mAdventureButton);
            yield return Button(940,"更多玩法 / 选关",g.mMoreWaysToPlayButton);
            yield return Button(947,"打开设置（不更改配置）",g.mOptionsButton);
            yield return new(965,"商店、用户管理",null,0,0,"human-only");
        }else if(phase=="more-ways"){
            yield return Button(941,"返回主菜单",g.mMoreWaysBackButton);
            yield return Button(942,"生存模式选关",g.mChallengePageSurvivalButton,g.ControlSurvivalEntryReady?"":"locked");
            yield return Button(943,"小游戏",g.mMiniGamesButton);
            yield return Button(944,"砸罐子",g.mVaseBreakerButton);
            yield return Button(945,"我是僵尸",g.mIZombieButton);
            var grid=g.mMiniGamesWidget;var scroll=g.mMiniGamesScrollWidget;
            if(grid==null||scroll==null)yield break;
            foreach(var c in grid.ControlCards()){
                string label=c.locked?"锁定关卡":((GameMode)c.mode).ToString();
                yield return Card(c.locked?996:10000+c.mode,label,scroll,grid,c.x,c.y,c.locked?"locked":"");
            }
            var pos=scroll.GetAbsPos();
            int x=(int)pos.x+scroll.mWidth/2,y=(int)pos.y+scroll.mHeight/2,max=Math.Max(0,grid.mWidth-scroll.mWidth);
            int cur=Math.Clamp(-(int)scroll.GetScrollOffset().x,0,max);
            foreach(int direction in new[]{-1,1}){
                int next=Math.Clamp(cur+direction*Math.Max(1,scroll.mWidth*2/3),0,max);
                yield return new(950+(direction+1)/2,direction<0?"向左翻页":"向右翻页",scroll,x,y,
                    next==cur?"at-end":"",()=>scroll.ScrollToPoint(new CGPoint(next,0),false));
            }
        }else if(phase=="challenge-select"){
            var screen=a.mChallengeScreen;
            yield return Button(946,"返回主菜单",screen.mBackButton);
            for(int i=0;i<ChallengeScreen.gChallengeDefs.Length;i++){
                var def=ChallengeScreen.gChallengeDefs[i]; if(def.mPage!=screen.mPageIndex)continue;
                var b=screen.mChallengeButton[i];
                yield return Card(11000+(int)def.mChallengeMode,def.mChallengeMode.ToString(),screen.mScrollWidget,b,
                    (b?.mWidth??0)/2,(b?.mHeight??0)/2,screen.mUnlockState!=UnlockingState.Off?"transition":
                    screen.MoreTrophiesNeeded(i)!=0?"locked":"");
            }
        }else if(phase=="options" && a.GetDialog(2) is NewOptionsDialog opts){
            yield return Button(948,"关闭设置",opts.mBackToGameButton);
            yield return new(970,"更改设置或重开",null,0,0,"human-only");
        }else if(phase=="lost" && a.GetDialog(17) is GameOverDialog over){
            yield return Button(949,"失败结算：返回主菜单",over.mMenuButton);
        }else if(phase=="award"){
            var w=a.mAwardScreen;
            yield return Drawn(960,"结算：继续 / 下一步",w,w.mStartButton);
            yield return Drawn(961,"结算：返回主菜单",w,w.mMenuButton);
            yield return Drawn(962,"继续成就展示",w,w.mContinueButton);
            if(w.mAwardType==AwardType.ForLevel) {
                var p=w.GetAbsPos();yield return new(963,"结算：原生返回键",w,(int)p.x+w.mWidth/2,(int)p.y+w.mHeight/2,
                    "",()=>w.BackButtonPress());
            }
        }
    }
    private bool DescribeMenu(LawnApp a, Action<ActionSpec> add,out string phase){
        phase=MenuPhase(a);if(phase=="")return false;
        foreach(var t in Targets(a,phase)){
            string reason=t.Reason!=""?t.Reason:!Hit(a,t.Owner,t.X,t.Y)?"offscreen-or-covered":!ai?"human-control":"";
            menuView.Add(new(t.Id,t.Label,reason=="",reason));
            if(reason=="")add(new(t.Id,t.Id==932?"start-adventure":"menu-select"));
        }
        return true;
    }
    private static string InvokeMenu(LawnApp a,ActionSpec action){
        var phase=MenuPhase(a);if(phase==""||Dragging(a))return "menu-changed";
        foreach(var t in Targets(a,phase))if(t.Id==action.id){
            if(t.Reason!=""||!Hit(a,t.Owner,t.X,t.Y))return "menu-unavailable";
            if(t.Navigate!=null)t.Navigate();
            else {
                var wm=a.mWidgetManager;
                wm.MouseMove(t.X,t.Y);
                if(!Hit(a,t.Owner,t.X,t.Y))return "menu-occluded";
                wm.MouseDown(t.X,t.Y,1);wm.MouseUp(t.X,t.Y,1);
            }
            return "menu-activated"; // Dispatch receipt, not proof of entering a level; request fresh state.
        }
        return "menu-stale";
    }
}
#endif
