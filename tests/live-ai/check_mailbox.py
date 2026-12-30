"""Local transport limits, no game/service/network; final mailbox guard tests."""
import pathlib,tempfile,sys,subprocess,json,time
root=pathlib.Path(__file__).resolve().parents[2];sys.path.insert(0,str(root/'tools'/'live-ai'))
from pvz_session import dump,session_path,command,serve
from pvz_cli import compact_state, model_view
from pvz_play import lines

def main():
    with tempfile.TemporaryDirectory(prefix='pvz-live-session-') as d:
        p=pathlib.Path(d);p.chmod(0o700);assert session_path(d)==p
        dump(p/'status.json',{'status':'starting'});assert command(p,{'op':'state'},.2)['error']=='session-not-ready'
        dump(p/'status.json',{'status':'ready'});(p/'request.lock').mkdir();assert command(p,{'op':'state'},.2)['error']=='another-command-outstanding';(p/'request.lock').rmdir()
        r=command(p,{'op':'state'},.2);assert r['error']=='mailbox-timeout' and r['result_unknown'] and not (p/'request.json').exists() and not (p/'request.lock').exists()
        try:command(p,{'op':'state','extra':'x'*9000},.2);raise AssertionError('accepted oversized')
        except ValueError:pass
        assert not (p/'request.lock').exists()
        (p/'server.lock').mkdir();serve(p) # duplicate broker returns before reading config or launching game
        assert not (p/'config.json').exists()
        try:session_path(str(p/'x'));raise AssertionError('accepted invalid directory')
        except ValueError:pass
        s={'epoch':4,'snapshot':11,'p':{'mask':[1,0],'frame':{'sun':100}},'legal':[{'id':0,'kind':'wait','slot':0},{'id':19,'kind':'plant','slot':1,'row':3,'col':1,'type':0}]}
        c=compact_state(s);assert c['epoch']==4 and c['snapshot']==11 and c['legal']==[{'id':0,'kind':'wait'},{'id':19,'kind':'plant','slot':1,'row':3,'col':1,'type':0}] and 'mask' not in c['p'] and 'mask' in s['p']
        s={'ok':True,'epoch':4,'snapshot':12,'phase':'award-on-board','p':{'award':{'id':45,'name':'Trophy','x':50,'y':75,'reason':'explicit-collect-award'}},'legal':[{'id':926,'kind':'collect-award','coinId':45,'type':13},{'id':940,'kind':'menu-select'},{'id':931,'kind':'create-profile'}]}
        assert compact_state(s)['legal'][0]['coinId']==45 and any('ID=45 Trophy' in line and '领取关卡奖励动作' in line for line in lines(s))
        assert [a['id'] for a in model_view(s)['legal']]==[926] and [a['id'] for a in model_view(s,allow_menu=True)['legal']]==[926,940]
    print('PASS: private session path, readiness, single writer, timeout cleanup, request limit, duplicate broker, invalid path, compact lease/action fidelity')
if __name__=='__main__':main()
