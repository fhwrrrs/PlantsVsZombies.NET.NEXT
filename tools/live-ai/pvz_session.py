"""Private local mailbox for separate shell invocations (DSH, humans, other agents).
No sockets, web endpoints, provider authentication, training or hidden data.
Every act still uses the exact native epoch/snapshot lease from last observation.
"""
from __future__ import annotations
import argparse, json, os, pathlib, re, subprocess, sys, tempfile, time, uuid
from pvz_cli import GameClient, bootstrap, operator_request, handoff, game_env, strict_int
MAX_REQUEST=8192
MAX_RESPONSE=2*1024*1024
REQUEST_ID=re.compile(r'^[0-9a-f]{32}$')

def dump(path,obj):
    temp=path.parent/(path.name+'.'+uuid.uuid4().hex+'.tmp')
    with temp.open('x',encoding='utf8') as f:json.dump(obj,f,separators=(',',':'),ensure_ascii=False)
    for attempt in range(6):
        try:os.replace(temp,path);break
        except PermissionError:
            if attempt==5:temp.unlink(missing_ok=True);raise
            time.sleep(.02)

def read(path,limit):
    if path.is_symlink():raise ValueError('symlink is not a mailbox message')
    with path.open('rb') as f:data=f.read(limit+1)
    if len(data)>limit:raise ValueError('mailbox message too large')
    return json.loads(data)

def session_path(path):
    p=pathlib.Path(path).resolve();base=pathlib.Path(tempfile.gettempdir()).resolve()
    if p.parent!=base or not p.name.startswith('pvz-live-session-') or not p.is_dir():raise ValueError('expected private directory returned by start')
    if os.name!='nt' and (p.stat().st_uid!=os.getuid() or p.stat().st_mode&0o077):raise ValueError('unsafe session directory ownership/permissions')
    return p

def state(p,status,**kw):dump(p/'status.json',{'status':status,**kw})
def status(p):return read(p/'status.json',MAX_REQUEST)
def finish_response(p,rid,reply):dump(p/('response-'+rid+'.json'),reply)

def start(args):
    game=pathlib.Path(args.game).resolve()
    if not game.is_file():raise ValueError('game file not found')
    dotnet=args.dotnet
    if '/' in dotnet or '\\' in dotnet:dotnet=str(pathlib.Path(dotnet).resolve())
    if not 15<=args.idle_seconds<=600:raise ValueError('idle-seconds must be 15..600')
    p=pathlib.Path(tempfile.mkdtemp(prefix='pvz-live-session-'));p.chmod(0o700)
    saves=pathlib.Path(args.saves).resolve() if args.saves else p/'saves'
    if saves.exists() and any(saves.iterdir()) and not args.allow_existing_saves:raise ValueError('use new saves or explicitly allow existing saves')
    cmd=[dotnet,str(game)] if game.suffix.lower()=='.dll' else [str(game)]
    cfg={'command':cmd,'saves':str(saves),'profile':args.bootstrap_profile,'idle_seconds':args.idle_seconds,'exit_on_finish':args.exit_game_on_finish}
    dump(p/'config.json',cfg);state(p,'starting',saves=str(saves))
    kw={'creationflags':subprocess.CREATE_NEW_PROCESS_GROUP|subprocess.DETACHED_PROCESS} if os.name=='nt' else {'start_new_session':True}
    with (p/'broker.log').open('ab') as log:
        proc=subprocess.Popen([sys.executable,str(pathlib.Path(__file__).resolve()),'_serve',str(p)],stdin=subprocess.DEVNULL,stdout=log,stderr=log,env=game_env(),**kw)
    return {'ok':True,'session':str(p),'status':'starting','pid':proc.pid,'saves':str(saves)}

def serve(p):
    # Never bind a second native game process to the same mailbox.
    try:(p/'server.lock').mkdir()
    except FileExistsError:return
    cfg=read(p/'config.json',MAX_REQUEST);g=None;released=False;last=time.monotonic();reason='broker-exit';last_prune=last
    log=(p/'actions.jsonl').open('a',encoding='utf8')
    def record(obj):log.write(json.dumps(obj,separators=(',',':'),ensure_ascii=False)+'\n');log.flush()
    try:
        g=GameClient(cfg['command'],cfg['saves'],game_log=p/'game.log')
        if cfg['profile']:bootstrap(g,cfg['profile'],log=record)
        state(p,'ready',saves=cfg['saves'],protocol=g.capabilities['protocol']);last=time.monotonic()
        while g.process.poll() is None:
            if time.monotonic()-last_prune>15:
                last_prune=time.monotonic()
                # Timed-out clients may have abandoned a late response; never
                # remove a response within the maximum command receive window.
                for stale in p.glob('response-*.json'):
                    try:
                        if time.time()-stale.stat().st_mtime>20:stale.unlink(missing_ok=True)
                    except (FileNotFoundError,PermissionError):pass
            if time.monotonic()-last>cfg['idle_seconds']:reason='idle-timeout';break
            req=p/'request.json'
            if not req.exists():time.sleep(.025);continue
            # Move before processing so a timed-out client may remove only unclaimed requests.
            work=p/'claimed.json'
            try:os.replace(req,work)
            except FileNotFoundError:continue
            rid=None;op=None
            try:
                env=read(work,MAX_REQUEST);rid=env.get('id');op=env.get('command')
                if not isinstance(rid,str) or not REQUEST_ID.fullmatch(rid) or not isinstance(op,dict):raise ValueError('invalid-envelope')
                deadline=env.get('deadline_ns');now=time.monotonic_ns()
                if not strict_int(deadline) or deadline<=now or deadline-now>10_000_000_000:reply={'ok':False,'error':'mailbox-expired'}
                else:
                    last=time.monotonic();reply=operator_request(g,op,record)
                finish_response(p,rid,reply)
                if g.closed:reason='native-channel-closed';break
                if op.get('op')=='quit-control' and reply.get('event')=='handoff':released=True;reason='operator-quit';break
            except (OSError,ValueError,TypeError,AttributeError) as exc:
                if isinstance(rid,str) and REQUEST_ID.fullmatch(rid):finish_response(p,rid,{'ok':False,'error':'invalid-mailbox-request'})
            finally:work.unlink(missing_ok=True)
        if g.process.poll() is not None:reason='game-exited'
    except Exception as exc:
        reason='broker-error';record({'event':'broker-error','type':type(exc).__name__});state(p,'failed',reason=reason,saves=cfg['saves'])
    finally:
        if g:
            if not released and g.process.poll() is None:handoff(g,reason,record)
            if reason!='broker-error':state(p,'released',reason=reason,saves=cfg['saves'])
            g.finish(terminate=cfg['exit_on_finish'])
        state(p,'closed' if reason!='broker-error' else 'failed',reason=reason,saves=cfg['saves']);log.close()

def command(p,op,timeout):
    if not isinstance(op,dict):raise ValueError('command must be JSON object')
    if not .2<=timeout<=10:raise ValueError('timeout must be .2..10 seconds')
    if status(p).get('status')!='ready':return {'ok':False,'error':'session-not-ready','session_status':status(p)}
    lock=p/'request.lock'
    try:lock.mkdir()
    except FileExistsError:return {'ok':False,'error':'another-command-outstanding'}
    rid=uuid.uuid4().hex;answer=p/('response-'+rid+'.json');pending=p/'request.json';deadline=time.monotonic_ns()+int(timeout*1e9)
    env={'id':rid,'deadline_ns':deadline,'command':op};published=False
    try:
        if len(json.dumps(env).encode('utf8'))>MAX_REQUEST:raise ValueError('command too large')
        if pending.exists() or (p/'claimed.json').exists():return {'ok':False,'error':'another-command-outstanding'}
        dump(pending,env);published=True
        while time.monotonic_ns()<deadline:
            if answer.exists():return read(answer,MAX_RESPONSE)
            time.sleep(.02)
        # If claimed, execution may have occurred already; never retry blindly.
        return {'ok':False,'error':'mailbox-timeout','result_unknown':True,'instruction':'query fresh state; do not repeat old actions'}
    finally:
        # Only the lock owner may remove the not-yet-claimed pending request.
        if published:pending.unlink(missing_ok=True)
        answer.unlink(missing_ok=True);lock.rmdir()

def main():
    parser=argparse.ArgumentParser(description='Local session CLI for ordinary live-v1 game (no network)');sub=parser.add_subparsers(dest='op',required=True)
    a=sub.add_parser('start');a.add_argument('--game',required=True);a.add_argument('--dotnet',default='dotnet');a.add_argument('--saves');a.add_argument('--allow-existing-saves',action='store_true');a.add_argument('--bootstrap-profile');a.add_argument('--idle-seconds',type=float,default=120);a.add_argument('--exit-game-on-finish',action='store_true')
    a=sub.add_parser('status');a.add_argument('--session',required=True)
    a=sub.add_parser('cmd');a.add_argument('--session',required=True);a.add_argument('--timeout',type=float,default=5);a.add_argument('json_command')
    a=sub.add_parser('_serve');a.add_argument('session')
    args=parser.parse_args()
    try:
        if args.op=='start':reply=start(args)
        elif args.op=='_serve':serve(session_path(args.session));return
        elif args.op=='status':reply=status(session_path(args.session))
        else:reply=command(session_path(args.session),json.loads(args.json_command),args.timeout)
    except (OSError,ValueError,TypeError,KeyError) as exc:reply={'ok':False,'error':str(exc)}
    print(json.dumps(reply,ensure_ascii=False,separators=(',',':')),flush=True)
if __name__=='__main__':main()
