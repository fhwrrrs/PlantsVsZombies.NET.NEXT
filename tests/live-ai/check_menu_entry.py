"""Real packaged game; starts a fresh disposable profile via public CLI only.
Usage: python check_menu_entry.py /path/to/Lawn.dll /path/to/dotnet
No resource assets or saves are included. Does not advance/reset the game clock.
"""
import json,os,pathlib,subprocess,sys,time
repo=pathlib.Path(__file__).resolve().parents[2]
session=[sys.executable,str(repo/'tools/live-ai/pvz_session.py')]
play=[sys.executable,str(repo/'tools/live-ai/pvz_play.py')]
def cli(args):return json.loads(subprocess.check_output(args,timeout=15))
def main(game,dotnet,route='adventure'):
    start=cli(session+['start','--game',game,'--dotnet',dotnet,'--idle-seconds','70','--exit-game-on-finish'])
    assert start['ok'],start
    path=start['session']; print("session",path,flush=True)
    def cmd(op):return cli(session+['cmd','--session',path,json.dumps(op)])
    def state():return cmd({'op':'state','compact':True})
    def until(pred, timeout=60):
        stop=time.monotonic()+timeout
        while time.monotonic()<stop:
            s=state()
            if pred(s):return s
            time.sleep(.12)
        raise AssertionError(('state condition timeout',s))
    def pick(id,name=None,timeout=30):
        s=until(lambda s: any(a['id']==id for a in s.get('legal',[])),timeout)
        a={'op':'act','epoch':s['epoch'],'snapshot':s['snapshot'],'id':id}
        if name:a['name']=name
        r=cmd(a); print("actual action",s['phase'],id,r.get('result',r.get('error')),flush=True);assert r['ok'],r
        time.sleep(.3)
    try:
        stop=time.monotonic()+100
        while time.monotonic()<stop:
            sts=cli(session+['status','--session',path])
            if sts['status']=='ready':break
            if sts['status'] in ('failed','closed'):raise RuntimeError(sts)
            time.sleep(.5)
        assert sts['status']=='ready',sts
        assert cmd({'op':'control','mode':'ai'})['ok']
        pick(930); pick(931,'CLITest')
        s=until(lambda s:s.get('phase')=='menu')
        print('MAIN',s['menu'],flush=True)
        txt=subprocess.check_output(play+['--session',path,'show'],text=True)
        assert '主菜单' in txt and '更多玩法' in txt and 'do ' in txt,txt
        s=cli(play+['--jsonl','--session',path,'show']);assert s['phase']=='menu'
        print("TEXT EXAMPLE",txt[:650],flush=True)
        stale=cmd({'op':'act','epoch':s['epoch'],'snapshot':s['snapshot']-1,'id':940});assert not stale['ok'],stale
        pick(947);s=until(lambda s:s.get('phase')=='options');pick(948);until(lambda s:s.get('phase')=='menu')
        pick(940);s=until(lambda s:s.get('phase')=='more-ways' and any(a['id']==941 for a in s.get('legal',[])))
        print('MORE WAYS',s['menu'],flush=True)
        assert any(m['reason']=='locked' for m in s['menu'])
        assert any(m['id']>=10000 and m['enabled'] for m in s['menu']),s['menu']
        if route=='endless':
            pick(10011)
            s=until(lambda s:s.get('mode')=='SurvivalEndlessStage1' and s.get('phase')=='chooser',75)
            s=until(lambda s: (s.get('deck') or {}).get('ready') and any(a['kind']=='deck-pick' for a in s['legal']))
            card=next(a for a in s['legal'] if a['kind']=='deck-pick');pick(card['id'])
            s=until(lambda s:any(a['kind']=='deck-remove' for a in s.get('legal',[])));pick(next(a['id'] for a in s['legal'] if a['kind']=='deck-remove'))
            print('PASS natural level entry and choose/remove: '+s['mode'],flush=True);return
        pick(941);s=until(lambda s:s.get('phase')=='menu')
        pick(932)
        s=until(lambda s:s.get('phase')=='playing' and s.get('tick',0)>10,70)
        print('BATTLE',s['phase'],s['tick'],len(s['legal']),flush=True)
        txt=subprocess.check_output(play+['--session',path,'show'],text=True)
        sample=next(line for line in txt.splitlines() if '] 种植 ' in line)
        print('BATTLE TEXT',sample,flush=True)
        pick(9100);until(lambda s:s.get('phase')=='paused');pick(9101);until(lambda s:s.get('phase')=='playing')
        if route=='award':
            # Capability acceptance on ordinary 1-1, not a training policy.
            # Check real targeted clicks at fixed known legal cells and let the native clock run.
            end=time.monotonic()+240; kinds=set()
            while time.monotonic()<end:
                s=state();phase=s['phase']
                if phase=='award':break
                if phase=='lost':raise AssertionError('ordinary 1-1 lost')
                select=next((a for a in s['legal'] if a['kind'] in ('collect-award','collect')),None)
                if select is None:select=next((a for a in s['legal'] if a['kind']=='plant' and a['row']==3 and a['col'] in (1,2,3,4,5,6)),None)
                if select is not None:
                    r=cmd({'op':'act','epoch':s['epoch'],'snapshot':s['snapshot'],'id':select['id']})
                    if r.get('ok'):kinds.add(r['result'])
                time.sleep(.14)
            print('TERMINAL',s['phase'],s['profileLevel'],kinds,s['menu'],flush=True);assert s['phase']=='award' and s['profileLevel']==2 and {'planted','collected','award-collected'}<=kinds
            pick(963);until(lambda s:s.get('phase')=='menu');print('PASS natural victory and native back to main menu',flush=True)
        assert cmd({'op':'control','mode':'human'})['owner']=='human'
        print('PASS CLI title → profile → main → level list → back → adventure → pause → resume → handoff',flush=True)
    finally:
        try:cmd({'op':'quit-control'})
        except Exception:pass
if __name__=='__main__':main(*sys.argv[1:])
