"""Verify the four late-ready isolated native W2000 runs, preserving failed
controller-start attempts separately. Never launches the game or an SDK script.
Outputs test metrics only, not saves or proprietary content.
"""
import argparse,collections,hashlib,json
from pathlib import Path
from formation_codec import decode,from_fe_board
from inspect_save import FogReader
from verify_results import actual,NAMES
KIND=('slow','variable','fast','top')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def board(path):return path/'isolated/docs/userdata/game1_14.dat'
def ids(rows):return {(v['row'],v['col'],v['type'],v['imitator']) for v in rows}
def load(root,kind):
    return json.loads((root/(kind+'-run')/'result.json').read_text())
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('initial',type=Path);p.add_argument('reconnected',type=Path);p.add_argument('--game-sha256',required=True)
    a=p.parse_args();formation=decode(Path(__file__).with_name('fe-toolkit.txt').read_text().strip())
    result={'attribution':'TemporalShards / PvZ-Intelligent-Cobless-script, 11217f6d6be5396e361edb6ac92584f47ee06297','rfc1437Code':formation.encode(),'scope':'locally authored independent ordinary FE-inspired script; one W2000 wave per connected test, not an entire original intelligent cobless script or a complete 2000-wave playthrough','candidateGLSha256':a.game_sha256,'failedControllerStarts':[],'cases':[]}
    for kind in KIND:
        first=load(a.initial,kind);root=a.initial
        if first['frames']==0:
            result['failedControllerStarts'].append(dict(kind=kind,frames=0,hostStop=first['hostStop'],driverCode=first['driverCode'],traceSha256=first['traceSha256'],unassistedOutcome=first['terminal']['outcome'] if first['terminal'] else None))
            root=a.reconnected
        folder=root/(kind+'-run');r=load(root,kind)
        source=board(root/(kind+'-source'));before=FogReader(source).parse()
        assert sha(source)==r['source']['boardSha256']==sha(board(a.initial/(kind+'-source')))
        assert before['stage']==99 and before['wave']==19 and len(before['plants'])==64 and len(before['ladders'])==4 and from_fe_board(before)==formation
        assert all(s['active'] and not s['refreshing'] and s['refreshTime']==s['refreshCounter']==0 for s in before['seeds'])
        assert r['traceSha256']==sha(folder/'trace.log') and from_fe_board(r['reloaded'])==formation
        w=r['firstWave20'];t=r['terminal'];ops=r['queued'];acks=r['acks']
        assert r['frames']>0 and w and t and r['driverCode']==0 and r['collector'] and r['collector']['enabled'] and r['collector']['scans']>0
        assert w['combatAlive']==50 and actual(w['combatActual'])==collections.Counter(before['nativeWave20'])
        assert t['cobs']==0 and all(x['observedTick']>=0 for x in acks if x.get('gameId') is not None)
        assert {q['rid'] for q in ops}<={q['rid'] for q in acks}
        assert r['nextChooser'] is not None if t['outcome']=='stage-transition' else r['nextChooser'] is None
        if r['nextChooser']:
            c=r['nextChooser'];assert c['stage']==100 and c['wave']==0 and c['sameBoard'] and t['flags']==200
        checkpoint=None
        try:
            end=FogReader(board(folder)).parse()
            checkpoint=dict(sha256=end['sha256'],stage=end['stage'],wave=end['wave'],tick=end['tick'],exactTerminal=(end['stage']==t['stage'] and end['wave']==t['wave'] and end['tick']==t['tick']))
            if checkpoint['exactTerminal']:
                assert end['plants']==t['plants'] and end['ladders']==t['ladders'] and end['sun']==t['sun']
        except FileNotFoundError:
            checkpoint={'notPresentAfterNativeEnd':True}
        counts=collections.Counter(x['result'] for x in acks)
        result['cases'].append(dict(kind=kind,seed=r['source']['seed'],roster=r['source']['roster'],deck=r['source']['deck'],sourceSha256=before['sha256'],traceSha256=r['traceSha256'],observedFrames=r['frames'],firstFrameTick=r['firstFrameTick'],lastFrameTick=r['lastFrameTick'],nativeCombatSpawn=50,nativeWave20ByType={NAMES[k]:v for k,v in sorted(actual(w['combatActual']).items())},spawnTick=w['tick'],outcome=t['outcome'],terminalTick=t['tick'],terminalFlags=t['flags'],combatRemaining=t['combatRemaining'],combatActual=t['combatActual'],initialLayers=len(before['plants']),terminalLayers=len(t['plants']),initialLadders=before['ladders'],terminalLadders=t['ladders'],missingInitialLayers=sorted(ids(before['plants'])-ids(t['plants'])),missingPermanent=t['missingPermanent'],initialSun=before['sun'],terminalSun=t['sun'],requests=len(ops),acks=len(acks),ackCounts=dict(counts),collector={k:r['collector'][k] for k in ('enabled','attempted','collected','byType','scans')},nativeFreeze=r['nativeFreeze'],nativeMorph=r['nativeMorph'],nativeCrater=r['nativeCrater'],publicObservations=r['publicObservations'],visibleColumnMasks=r['visibleColumnMasks'],nativeNextChooser=r['nextChooser'],saveAfterGame=checkpoint,hostStop=r['hostStop'],nativePlantEvents=r['nativePlantEvents'],nativeRemovedEvents=r['nativeRemovedEvents']))
    result['connectedComplete']=len(result['cases']);print(json.dumps(result,indent=2,ensure_ascii=False,sort_keys=True))
if __name__=='__main__':main()
