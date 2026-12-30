"""Model-agnostic JSON-lines broker for ordinary real-time PvZ NEXT.
No external service is contacted by this file. Native game and model processes
are separate. The single outstanding native snapshot lease is never extended.
"""
from __future__ import annotations
import argparse, collections, json, os, pathlib, queue, subprocess, sys, tempfile, threading, time

PREFIX=b'PVZLIVE1 '
NATIVE_LIMIT=2*1024*1024
MODEL_LIMIT=64*1024
class BridgeError(RuntimeError): pass
class AgentError(RuntimeError): pass

def game_env():
    # Keep only ordinary runtime/display/OS variables. Never pass model API keys,
    # auth tokens, arbitrary user shell variables, or proxy secrets to the game.
    exact={'PATH','HOME','USER','LOGNAME','LANG','LANGUAGE','DISPLAY','WAYLAND_DISPLAY','XAUTHORITY','LD_LIBRARY_PATH','ALSOFT_DRIVERS','LIBGL_ALWAYS_SOFTWARE','LP_NUM_THREADS','SYSTEMROOT','SYSTEMDRIVE','WINDIR','USERPROFILE','APPDATA','LOCALAPPDATA','TEMP','TMP','TMPDIR','COMSPEC','PATHEXT','PROGRAMFILES','PROGRAMFILES(X86)','PROCESSOR_ARCHITECTURE','NUMBER_OF_PROCESSORS'}
    return {key:value for key,value in os.environ.items() if key.upper() in exact or key.upper().startswith(('LC_','SDL_','DOTNET_','XDG_','MONOGAME_','MESA_','VK_')) and not any(x in key.upper() for x in ('KEY','TOKEN','SECRET','PASSWORD','CREDENTIAL'))}

def argv_json(value):
    command=json.loads(value)
    if not isinstance(command,list) or not command or any(not isinstance(x,str) or not x or '\x00' in x for x in command):raise ValueError('agent command must be a nonempty JSON array of strings')
    return command

def strict_int(value):return isinstance(value,int) and not isinstance(value,bool)

def kill_child(process):
    if process.poll() is None:
        process.terminate()
        try:process.wait(timeout=3)
        except subprocess.TimeoutExpired:process.kill();process.wait(timeout=3)

def drain(stream,log=None,tail=None):
    for line in iter(stream.readline,b''):
        if tail is not None: tail.append(line.decode('utf-8','replace').rstrip()[:300])
        if log is not None:log.write(line);log.flush()

class GameClient:
    def __init__(self, command, saves, *, timeout=240, game_log=None):
        args=[*map(str,command),'-machine-control=live-v1','-storage='+str(pathlib.Path(saves).resolve())]
        # Executable or absolute DLL path; game owns ordinary graphics, audio,
        # seed selection, save progression and real-time clock.
        cwd=pathlib.Path(command[-1]).resolve().parent
        self.process=subprocess.Popen(args,cwd=cwd,env=game_env(),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=-1)
        self.answers=queue.Queue(maxsize=2);self.closed=False;self.lock=threading.Lock();self.tail=collections.deque(maxlen=32)
        self.log=open(game_log,'ab') if game_log else None
        self.reader=threading.Thread(target=self._read,daemon=True);self.reader.start()
        self.errors=threading.Thread(target=drain,args=(self.process.stderr,self.log,self.tail),daemon=True);self.errors.start()
        try:
            self.capabilities=self.ask('hello',timeout=timeout)
            if self.capabilities.get('protocol')!='pvzlive1' or self.capabilities.get('training') is not False:raise BridgeError('not the live game protocol')
        except BaseException:
            self.close_input();kill_child(self.process);raise
    def _read(self):
        try:
            while True:
                line=self.process.stdout.readline(NATIVE_LIMIT+1)
                if not line:break
                if len(line)>NATIVE_LIMIT:raise BridgeError('oversized native line')
                if line.startswith(PREFIX):self.answers.put(json.loads(line[len(PREFIX):]))
                else:
                    self.tail.append(line.decode('utf-8','replace').rstrip()[:300])
                    if self.log:self.log.write(line);self.log.flush()
        except BaseException as exc:
            self.tail.append(str(exc))
        finally:
            try:self.answers.put_nowait(None)
            except queue.Full:pass
    def ask(self,command,*,timeout=5):
        if not command.isascii() or not command.isprintable() or len(command)>256:raise ValueError('bounded native command required')
        with self.lock:
            if self.closed:raise BridgeError('game channel closed')
            try:
                self.process.stdin.write((command+'\n').encode('ascii'));self.process.stdin.flush();answer=self.answers.get(timeout=timeout)
            except (OSError,queue.Empty) as exc:
                # A late answer cannot be assigned to a subsequent request.
                self.close_input();raise BridgeError('game channel timeout or disconnect; controller input closed') from exc
            if not isinstance(answer,dict):self.close_input();raise BridgeError('game stream closed or invalid response')
            return answer
    def state(self,timeout=5): return self.ask('state',timeout=timeout)
    def control(self,mode):
        if mode not in ('human','ai'):raise ValueError('owner must be human or ai')
        return self.ask('control '+mode)
    def act(self,state,action_id,name=None,*,col100=None):
        if not all(strict_int(x) for x in (state['epoch'],state['snapshot'],action_id)):raise ValueError('integer epoch/snapshot/action id required')
        cmd=f"act {state['epoch']} {state['snapshot']} {action_id}"
        if name is not None:
            if not isinstance(name,str) or not 1<=len(name)<=12 or not name.isascii() or not all(c.isalnum() or c=='-' for c in name):raise ValueError('profile name: 1-12 ASCII letters/digits/hyphen')
            cmd+=' '+name
        if col100 is not None:
            if name is not None or not strict_int(col100) or not 50<=col100<=950:raise ValueError('col100 must be integer 50..950, fire-cob only')
            cmd+=' c:'+str(col100)
        return self.ask(cmd)
    def close_input(self):
        if not self.closed:
            self.closed=True
            try:self.process.stdin.close()
            except OSError:pass
    def finish(self,terminate=False):
        self.close_input()
        if terminate:kill_child(self.process)
        else:
            # Keep draining game output while the player continues normally.
            # A second Ctrl+C exits the broker; no further AI control exists.
            self.process.wait()
        if self.log:self.log.close()

class ExternalAgent:
    def __init__(self,argv):
        self.process=subprocess.Popen(argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=-1)
        self.answers=queue.Queue(maxsize=2);self.tail=collections.deque(maxlen=8);self.closed=False;self.serial=0
        threading.Thread(target=drain,args=(self.process.stderr,None,self.tail),daemon=True).start()
        threading.Thread(target=self._read,daemon=True).start()
    def _read(self):
        try:
            while True:
                line=self.process.stdout.readline(MODEL_LIMIT+1)
                if not line:break
                if len(line)>MODEL_LIMIT:raise AgentError('oversized model output')
                self.answers.put(json.loads(line))
        except BaseException:
            # Never log untrusted model stdout or exception bodies; output may
            # contain private accidental text. Controller gets a bounded error.
            pass
        finally:
            try:self.answers.put_nowait(None)
            except queue.Full:pass
    def choose(self,state,timeout_ms):
        if self.closed:raise AgentError('model process closed')
        if not 50<=timeout_ms<=2800:raise ValueError('model deadline 50..2800ms')
        self.serial+=1;request_id=self.serial
        payload=json.dumps({'kind':'observation','request_id':request_id,'deadline_ms':timeout_ms,'state':state},separators=(',',':'),ensure_ascii=True).encode('ascii')+b'\n'
        if len(payload)>NATIVE_LIMIT:raise AgentError('observation exceeds limit')
        # A blocked stdin write (model does not read) also cannot freeze game;
        # write on a separate daemon thread and wait under the same deadline.
        sent=queue.Queue(maxsize=1);start=time.monotonic()
        def write():
            try:self.process.stdin.write(payload);self.process.stdin.flush();sent.put(True)
            except BaseException:sent.put(False)
        threading.Thread(target=write,daemon=True).start()
        try:
            if not sent.get(timeout=timeout_ms/1000):raise AgentError('model input disconnected')
            remaining=timeout_ms/1000-(time.monotonic()-start)
            if remaining<=0:raise queue.Empty
            answer=self.answers.get(timeout=remaining)
            if not isinstance(answer,dict) or set(answer) not in ({'request_id','action_id'},{'request_id','action_id','col100'}) or not strict_int(answer['request_id']) or answer['request_id']!=request_id or not strict_int(answer['action_id']):raise AgentError('model invalid, stale or disconnected response')
            if time.monotonic()-start>timeout_ms/1000:raise AgentError('model response expired')
            if 'col100' in answer:
                if not strict_int(answer['col100']) or not 50<=answer['col100']<=950:raise AgentError('invalid cob aim')
                return (answer['action_id'],answer['col100'])
            return answer['action_id']
        except queue.Empty as exc:
            self.close();raise AgentError('model deadline exceeded; no action issued') from exc
        except BaseException:
            self.close();raise
    def close(self):
        if not self.closed:
            self.closed=True
            # Kill first to unblock a pipe writer; never wait on model input.
            kill_child(self.process)
            try:self.process.stdin.close()
            except OSError:pass

def model_view(state,allow_pause=False,allow_menu=False):
    # Model never receives native process commands, paths, key material or
    # operator-only profile/menu action IDs. Legal actions are authoritative.
    hidden={'create-profile'}
    if not allow_menu:hidden.update(('title-continue','start-adventure','menu-select'))
    if not allow_pause:hidden.update(('pause','resume'))
    clean={k:state[k] for k in ('protocol','epoch','snapshot','tick','phase','scene','mode','level','paused','complete','p','deck','menu','dialog','readOnlyReason') if k in state}
    clean['legal']=[a for a in state.get('legal',[]) if a['kind'] not in hidden]
    return clean

def handoff(game,reason,log=None):
    # Even if the control path has disconnected, native EOF releases ownership.
    try:game.ask('cancel');result=game.control('human')
    except (BridgeError,OSError):result={'ok':False,'result':'channel-closed-human-on-EOF'}
    event={'event':'handoff','reason':reason,'result':result}
    if log:log(event)
    return event

def run_agent(game,agent,*,deadline_ms=2200,interval=.4,max_seconds=600,allow_pause=False,allow_menu=False,log=None):
    begin=time.monotonic();receipts=collections.Counter();decisions=0;previous=None
    try:
        while time.monotonic()-begin<max_seconds:
            s=game.state();view=model_view(s,allow_pause,allow_menu)
            view['previous_action_result']=previous
            if s['owner']!='ai':return {'event':'stopped','reason':'human-control','state':s,'decisions':decisions,'receipts':dict(receipts)}
            if not allow_menu and s['phase'] in ('award','lost'):return {'event':'terminal','state':s,'decisions':decisions,'receipts':dict(receipts)}
            if s['phase'] in ('loading','new-profile','inactive','unsupported-cheat-or-speed-mode') or (not allow_menu and s['phase'] in ('title-ready','menu','more-ways','options','challenge-select','menu-transition')):
                # Setup/user decisions are operator-only, not sent to the model.
                if s['phase'] in ('title-ready','new-profile','menu','more-ways','options','challenge-select','unsupported-cheat-or-speed-mode') or s.get('modal',False):return {'event':'stopped','reason':'operator-action-required','state':s,'decisions':decisions,'receipts':dict(receipts)}
                time.sleep(interval);continue
            legal={a['id'] for a in view['legal']}
            if not legal or legal=={0}:
                if s['phase']=='paused' and not allow_pause:return {'event':'stopped','reason':'operator-resume','state':s,'decisions':decisions,'receipts':dict(receipts)}
                time.sleep(interval);continue
            start=time.monotonic()
            choice=agent.choose(view,deadline_ms)
            action,aim=choice if isinstance(choice,tuple) else (choice,None)
            if aim is not None and not any(a['id']==action and a['kind']=='fire-cob' for a in view['legal']):raise AgentError('aim only valid for fire-cob')
            if action not in legal:raise AgentError('model selected action absent from observed legal list')
            result=(game.act(s,action,col100=aim) if aim is not None else game.act(s,action));decisions+=1
            previous={k:v for k,v in result.items() if k in ('ok','executed','result','error','id','tick')}
            receipts[result.get('result',result.get('error','unknown'))]+=1
            if log:log({'event':'action','phase':s['phase'],'epoch':s['epoch'],'snapshot':s['snapshot'],'tick':s['tick'],'action':action,'response':result})
            if result.get('error') in ('human-control','controller-error') or result.get('owner')=='human':return {'event':'stopped','reason':'human-handoff','decisions':decisions,'receipts':dict(receipts),'result':result}
            # Expired/invalid native receipt is never automatically reissued.
            time.sleep(max(0,interval-(time.monotonic()-start)))
        return {'event':'stopped','reason':'run-time-limit','decisions':decisions,'receipts':dict(receipts)}
    except (AgentError,BridgeError,KeyboardInterrupt) as exc:
        result=handoff(game,'operator-interrupt' if isinstance(exc,KeyboardInterrupt) else str(exc),log)
        return {'event':'stopped','reason':'agent-or-channel-stopped','decisions':decisions,'receipts':dict(receipts),'handoff':result}
    finally:
        agent.close()

def bootstrap(game,name,*,timeout=240,log=None):
    """Explicit operator authorization for a new local profile and Adventure.
    No arbitrary UI navigation, warning dismissal, unlocks or save mutations.
    """
    answer=game.control('ai')
    if not answer.get('ok'):raise BridgeError('cannot enable AI control')
    stop=time.monotonic()+timeout
    while time.monotonic()<stop:
        s=game.state(timeout=30)
        if s['phase']=='playing':return s
        if s['phase']=='chooser':return s
        if s['owner']!='ai':raise BridgeError('human took over during setup')
        action=next((a for a in s['legal'] if a['kind'] in ('title-continue','create-profile','start-adventure')),None)
        if action:
            result=game.act(s,action['id'],name if action['kind']=='create-profile' else None)
            if log:log({'event':'operator-bootstrap','action':action['kind'],'result':result})
            if not result.get('ok') and result.get('error') not in ('stale-epoch','stale-snapshot','expired-snapshot','throttled'):raise BridgeError('ordinary setup action refused: '+str(result.get('result',result.get('error'))))
        elif s.get('modal',False):raise BridgeError('ordinary game dialog requires human decision')
        time.sleep(.25)
    raise BridgeError('ordinary setup timeout')

def compact_state(s):
    """Same native lease, human-readable material without duplicate tensor mask."""
    out=dict(s)
    if isinstance(out.get('p'),dict):
        out['p']={k:v for k,v in out['p'].items() if k!='mask'}
    fields={'plant':('slot','row','col','type'),'shovel':('row','col','type','plantId'),
            'fire-cob':('row','col','plantId','targetRow'),'collect':('coinId','type'),'collect-award':('coinId','type'),'deck-pick':('type',),'deck-remove':('slot','type')}
    out['legal']=[{k:a[k] for k in ('id','kind',*fields.get(a['kind'],())) if k in a} for a in s.get('legal',[])]
    return out

def operator_request(game,r,log=None):
    if not isinstance(r,dict):return {'ok':False,'error':'object-required'}
    try:
        op=r['op']
        if op=='state':
            ans=game.state()
            if r.get('compact') is True:ans=compact_state(ans)
        elif op=='control':ans=game.control(r['mode'])
        elif op=='cancel':ans=game.ask('cancel')
        elif op=='act':
            if 'col100' in r and (not strict_int(r['col100']) or not 50<=r['col100']<=950):raise ValueError('col100 must be integer 50..950')
            params={'col100':r['col100']} if 'col100' in r else {}
            ans=game.act(r,int(r['id']) if strict_int(r['id']) else -1,r.get('name'),**params)
        elif op=='quit-control':ans=handoff(game,'operator-quit',log)
        else:ans={'ok':False,'error':'unsupported-operator-command'}
    except (ValueError,KeyError,TypeError,BridgeError) as e:ans={'ok':False,'error':str(e)}
    if log:log({'event':'operator','result':ans if r.get('op')!='state' else {'phase':ans.get('phase'),'snapshot':ans.get('snapshot'),'epoch':ans.get('epoch'),'tick':ans.get('tick')}})
    return ans

def manual(game,log=None):
    # Local JSON lines. stdout is responses; no network or hidden side channel.
    for line in sys.stdin:
        try:r=json.loads(line)
        except (ValueError,TypeError):r=None
        ans=operator_request(game,r,log)
        print(json.dumps(ans,separators=(',',':'),ensure_ascii=False),flush=True)
        if isinstance(r,dict) and r.get('op')=='quit-control':return

def main():
    p=argparse.ArgumentParser(description='PvZ NEXT native real-time JSON/stdio CLI; external agents only by explicit argv')
    p.add_argument('--game',required=True);p.add_argument('--dotnet',default='dotnet');p.add_argument('--saves');p.add_argument('--allow-existing-saves',action='store_true');p.add_argument('--bootstrap-profile',help='explicit operator-only new-profile name and start Adventure');p.add_argument('--agent-command',help='JSON argv array; no shell');p.add_argument('--deadline-ms',type=int,default=2200);p.add_argument('--interval',type=float,default=.4);p.add_argument('--max-seconds',type=float,default=600);p.add_argument('--allow-model-pause',action='store_true');p.add_argument('--allow-menu',action='store_true',help='allow legal menu navigation; never create a profile or confirm destructive dialogs');p.add_argument('--log');p.add_argument('--game-log');p.add_argument('--exit-game-on-finish',action='store_true',help='explicitly close game after broker work (default leave running)')
    args=p.parse_args();game_file=pathlib.Path(args.game).resolve();saves=pathlib.Path(args.saves).resolve() if args.saves else pathlib.Path(tempfile.mkdtemp(prefix='pvz-live-saves-'))
    if saves.exists() and any(saves.iterdir()) and not args.allow_existing_saves:p.error('existing save directory requires --allow-existing-saves; ordinary game writes progression')
    if not game_file.is_file():p.error('game executable/DLL not found')
    if not 50<=args.deadline_ms<=2800 or args.interval<.15 or args.max_seconds<=0:p.error('invalid deadline/interval/run duration')
    argv=[args.dotnet,str(game_file)] if game_file.suffix.lower()=='.dll' else [str(game_file)]
    if len(argv)==2 and os.sep in args.dotnet:argv[0]=str(pathlib.Path(args.dotnet).resolve())
    model_argv=argv_json(args.agent_command) if args.agent_command else None
    print('Ordinary save directory: '+str(saves),file=sys.stderr,flush=True)
    game=GameClient(argv,saves,game_log=args.game_log)
    file=open(args.log,'a',encoding='utf8') if args.log else None
    def write(entry):
        if file:file.write(json.dumps(entry,separators=(',',':'),ensure_ascii=False)+'\n');file.flush()
    try:
        if args.bootstrap_profile:bootstrap(game,args.bootstrap_profile,log=write)
        if model_argv:
            if not game.control('ai').get('ok'):raise BridgeError('could not enable AI')
            answer=run_agent(game,ExternalAgent(model_argv),deadline_ms=args.deadline_ms,interval=args.interval,max_seconds=args.max_seconds,allow_pause=args.allow_model_pause,allow_menu=args.allow_menu,log=write)
            print(json.dumps(answer,ensure_ascii=False),flush=True);write(answer);handoff(game,'agent-run-finished',write)
        if not model_argv or not args.exit_game_on_finish:manual(game,write)
    except KeyboardInterrupt:handoff(game,'operator-interrupt',write)
    finally:
        if file:file.close()
        game.finish(terminate=args.exit_game_on_finish)
if __name__=='__main__':main()
