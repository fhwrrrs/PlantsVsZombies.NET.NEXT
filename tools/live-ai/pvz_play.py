"""Terminal view of a live-v1 session. No dependencies, network or desktop automation."""
from __future__ import annotations
import argparse
import json
import shlex
from pvz_session import session_path, command, start, status

PHASE = {"loading":"加载中","title-ready":"标题画面","new-profile":"新建存档","menu":"主菜单",
         "more-ways":"更多玩法","menu-transition":"菜单切换中","challenge-select":"生存 / 挑战选关",
         "chooser":"选卡","playing":"战斗","paused":"暂停","award":"结算","award-on-board":"场上奖励",
         "options":"设置","lost":"失败","inactive":"当前界面只读","unsupported-cheat-or-speed-mode":"非普通模式"}
KIND = {"wait":"等待","resume":"继续游戏","pause":"暂停","deck-pick":"选卡","deck-remove":"撤卡",
        "deck-start":"开始战斗","collect-award":"领取关卡奖励","title-continue":"进入游戏",
        "create-profile":"创建新档","start-adventure":"进入冒险","plant":"种植","shovel":"铲除",
        "collect":"拾取","fire-cob":"发炮","menu-select":"菜单选项"}
REASON = {"unsupported-or-transition":"此界面只读或正在切换","wait-for-native-ui":"等待原生界面就绪","human-confirmation-required":"需要玩家决定原生弹窗","locked":"尚未解锁","hidden":"当前不可见","disabled":"当前已禁用","hidden-or-disabled":"未显示或已禁用",
          "transition":"动画尚未结束","at-end":"已到页边","offscreen-or-covered":"不在可点击区域（可尝试翻页）",
          "human-control":"当前由玩家控制","human-only":"仅限玩家操作","menu-unavailable":"选项已不可用",
          "stale-snapshot":"观察已被替换","expired-snapshot":"观察已过期","stale-epoch":"界面或控制权已改变",
          "throttled":"操作过快","action-not-legal-in-snapshot":"该选项不在本次可用列表"}
REASON.update({"special-drop-occluded":"目标被交互道具遮挡，不会穿透","interactive-drop-not-ordinary":"交互道具，不能作为普通掉落物领取","requires-award-phase-and-explicit-collection":"须等到奖励阶段后专门领取","explicit-collect-award":"只能使用本次列出的领取关卡奖励动作","occluded":"目标已被遮挡","cob-source-occluded":"炮身被遮挡","award-occluded":"奖励被遮挡"})
def describe_drop(d):
    return f"ID={d.get('id')} {d.get('name') or d.get('type')} 位置=({d.get('x')},{d.get('y')})："+REASON.get(d.get('reason'),str(d.get('reason') or ''))
def lines(s):
    if not s.get("ok"): return ["读取失败："+str(s.get("error",s.get("reason","未知")))]
    ep, sn = s["epoch"], s["snapshot"]
    phase=s.get('phase','?')
    out=[f"界面：{PHASE.get(phase,phase)} ({phase})  模式：{s.get('mode')}  控制：{s.get('owner')}  刻：{s.get('tick')}",
         f"观察：epoch={ep} snapshot={sn}  仅本次观察有效；目标变化或超时请重新 show。"]
    if s.get('modal'): out.append("有游戏弹窗："+str(s.get('dialog') or '请由玩家处理未列出的确认。'))
    if s.get("readOnlyReason"): out.append("只读原因："+REASON.get(s["readOnlyReason"],s["readOnlyReason"]))
    p=s.get('p') or {}; frame=p.get('frame') or {}
    if frame:
        out.append(f"波 {frame.get('wave')}  阳光 {frame.get('sun')}  行×列 {frame.get('rows')}×{frame.get('cols')}"+
                   ("；敌人信息受遮挡" if frame.get("enemiesHidden") else ""))
        for title,arr in [('卡槽',frame.get('seeds')),('植物',frame.get('plants')),('可见僵尸',frame.get('zombies')),('掉落物',p.get('coins')),('玉米炮',p.get('cobs') or frame.get('cobs'))]:
            if arr is not None: out.append(title+"："+json.dumps(arr,ensure_ascii=False,separators=(',',':')))
    for drop in p.get('specialDrops',[]):out.append('特殊掉落：'+describe_drop(drop))
    if p.get('award'):out.append('关卡奖励：'+describe_drop(p['award']))
    if s.get('deck') is not None: out.append("卡组："+json.dumps(s['deck'],ensure_ascii=False,separators=(',',':')))
    menus={m['id']:m for m in s.get('menu',[])}
    for a in s.get('legal',[]):
        i,k=a['id'],a['kind']; title=menus.get(i,{}).get('label',KIND.get(k,k))
        params=' '.join(f"{key}={v}" for key,v in a.items() if key not in ('id','kind') and v not in (-1,None))
        suffix=" --name Player" if k=='create-profile' else " --col100 875" if k=='fire-cob' else ""
        out.append(f"[{i}] {title} {params}  →  do {ep} {sn} {i}{suffix}")
    for i,m in menus.items():
        if not m['enabled']: out.append(f"[{i}] {m['label']}（不可用：{REASON.get(m['reason'],m['reason'])}）")
    if not s.get('legal'):out.append("无可执行选项。请看界面或控制权说明。")
    return out

def action_args(p):
    p.add_argument('epoch',type=int);p.add_argument('snapshot',type=int);p.add_argument('id',type=int)
    p.add_argument('--name');p.add_argument('--col100',type=int)
def run(argv=None):
    p=argparse.ArgumentParser(description="PvZ NEXT 文字控制台：状态、菜单和合法动作；--jsonl 为逐行 JSON")
    p.add_argument('--session',help='start 返回的目录（后续操作必需）');p.add_argument('--jsonl',action='store_true')
    subs=p.add_subparsers(dest='verb',required=True)
    a=subs.add_parser('start');a.add_argument('--game',required=True);a.add_argument('--dotnet',default='dotnet')
    a.add_argument('--saves');a.add_argument('--allow-existing-saves',action='store_true');a.add_argument('--bootstrap-profile')
    a.add_argument('--idle-seconds',type=float,default=120);a.add_argument('--exit-game-on-finish',action='store_true')
    for n in ('show','status','release','console'):subs.add_parser(n)
    a=subs.add_parser('control');a.add_argument('owner',choices=['ai','human'])
    action_args(subs.add_parser('do'))
    args=p.parse_args(argv)
    def display(rec):
        if args.jsonl:print(json.dumps(rec,ensure_ascii=False,separators=(',',':')),flush=True);return
        if rec.get('phase') and 'epoch' in rec:print('\n'.join(lines(rec)),flush=True);return
        label=rec.get('result') or rec.get('error') or rec.get('status') or rec.get('event') or ''
        if not isinstance(label,str):label=str(label)
        print(('失败：' if rec.get('ok') is False else '回执：')+REASON.get(label,label)+' '+json.dumps(rec,ensure_ascii=False),flush=True)
        if rec.get('ok') is False:print("输入 show 重新观察，核对目标。不要重试旧命令。",flush=True)
    if args.verb=='start':
        display(start(args));return
    if not args.session:p.error("请指定 --session <start返回目录>")
    path=session_path(args.session)
    def show():
        rec=command(path,{'op':'state','compact':True},5);display(rec);return rec
    def dispatch(verb,rest):
        if verb=='show':return show()
        if verb=='status':return display(status(path))
        if verb=='release':return display(command(path,{'op':'quit-control'},5))
        if verb=='control':
            if len(rest)!=1 or rest[0] not in ('human','ai'):raise ValueError('control ai|human')
            op={'op':'control','mode':rest[0]}
        elif verb=='do':
            act=argparse.ArgumentParser(prog='do',exit_on_error=False);action_args(act);a=act.parse_args(rest)
            op={'op':'act','epoch':a.epoch,'snapshot':a.snapshot,'id':a.id}
            if a.name is not None:op['name']=a.name
            if a.col100 is not None:op['col100']=a.col100
        else:raise ValueError('可用：show、status、control ai|human、do E S ID、release、exit')
        display(command(path,op,5));return show()
    if args.verb=='console':
        if not args.jsonl:print("输入 show；按输出的 do 命令操作。exit 离开本终端，release 交回玩家。",flush=True)
        while True:
            try:parts=shlex.split(input())
            except EOFError:break
            if not parts:continue
            if parts[0]=='exit':break
            try:dispatch(parts[0],parts[1:])
            except (OSError,ValueError,SystemExit,argparse.ArgumentError) as e:display({'ok':False,'error':str(e)})
            if parts[0]=='release':break
    elif args.verb=='do':
        rest=[str(args.epoch),str(args.snapshot),str(args.id)]
        if args.name is not None:rest+=['--name',args.name]
        if args.col100 is not None:rest+=['--col100',str(args.col100)]
        dispatch('do',rest)
    else:dispatch(args.verb,[args.owner] if args.verb=='control' else [])
if __name__=='__main__':
    try:run()
    except (OSError,ValueError) as e:raise SystemExit(str(e))
