"""Cross-check frozen game observations with exact source and native end saves.
No gameplay rerun; no native executable launch. Output only anonymous test data.
"""
import argparse,collections,hashlib,json
from pathlib import Path
from formation_codec import decode,from_fe_board
from website_codec import to_website,from_website
from inspect_save import FogReader
NAMES='Normal Flag TrafficCone Polevaulter Pail Newspaper Door Football Dancer BackupDancer DuckyTube Snorkel Zamboni Bobsled DolphinRider JackInTheBox Balloon Digger Pogo Yeti Bungee Ladder Catapult Gargantuar Imp Boss PeaHead WallnutHead JalapenoHead GatlingHead SquashHead TallnutHead RedeyeGargantuar'.split()

def actual(text):
    return collections.Counter({NAMES.index(k):int(n) for entry in text.split(',') if entry for k,n in [entry.split(':')]})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('raw_dir',type=Path);p.add_argument('short_dir',type=Path);p.add_argument('toolkit_code');a=p.parse_args()
    f=decode(a.toolkit_code);web=to_website(f);assert f.encode()==a.toolkit_code and from_website(web)==f
    local=json.loads((Path(__file__).parent/'website-native-proof.json').read_text());assert local['result']=='PASS' and local['exactNativeOutput'] and local['reimportStable'] and local['gridCount']==54 and local['objects']==68 and hashlib.sha256(local['nativeText'].encode()).hexdigest()==local['sha256NativeText'] and local['nativeText']==web and from_website(local['nativeText']).encode()==a.toolkit_code
    data={'attribution':'TemporalShards / PvZ-Intelligent-Cobless-script, 11217f6d6be5396e361edb6ac92584f47ee06297','rfc1437Code':f.encode(),'websiteCode':web.rstrip(),'websiteLiveImportVerified':True,'originalPublicWebsiteLiveImportVerified':False,'localReplicaVerification':local,'formation':f.canonical(),'candidateGLSha256':'ab14590c4e772ebc0693d7d49c2909af3638fd4a9ac3d4660f2dc58e05dbea21','cases':[]}
    for k in ('slow','variable','fast','top'):
        base=a.raw_dir;r=json.loads((base/(k+'-run')/'result.json').read_text());t=r['terminal']
        before=FogReader(base/(k+'-source')/'isolated/docs/userdata/game1_14.dat').parse();end=FogReader(base/(k+'-run')/'isolated/docs/userdata/game1_14.dat').parse()
        assert r['traceSha256']==sha(base/(k+'-run')/'trace.log') and r['source']['boardSha256']==before['sha256']
        assert from_fe_board(before)==from_fe_board(r['reloaded'])==f and from_fe_board(before).encode()==a.toolkit_code
        assert before['stage']==end['stage']==99 and before['wave']==19 and end['wave']==20 and end['tick']==t['tick'] and end['nextStageCounter']==499 and end['sun']==t['sun'] and end['plants']==t['plants'] and end['ladders']==t['ladders'] and r['driverCode']==0
        assert not before['combatActors'] and all(z['fromWave']==-2 for z in before['previewActors']+end['previewActors'])
        assert collections.Counter(z['type'] for z in before['previewActors'])==collections.Counter(z['type'] for z in end['previewActors'])
        pre=collections.Counter(z['type'] for z in before['previewActors']);first=actual(r['firstWave20']['actual']);spawn=first-pre
        assert first==spawn+pre and sum(spawn.values())==50 and dict(sorted(spawn.items()))==before['nativeWave20']==end['nativeWave20']
        assert t['remaining']==len(end['combatActors'])+len(end['previewActors'])
        ids=lambda xs:{(v['row'],v['col'],v['type'],v['imitator']) for v in xs}
        missing=sorted(ids(before['plants'])-ids(end['plants']));assert all(m[2]==10 for m in missing)
        assert len(before['plants'])==64 and len(before['ladders'])==len(end['ladders'])==4
        ops=r['queued'];acks=r['acks'];assert len(ops)==len(acks) and not r['nativeFreeze']
        assert {q['rid'] for q in ops}=={q['rid'] for q in acks}
        assert all(s['refreshing'] and s['refreshTime']==3500 and s['refreshCounter']==1 for s in before['seeds'] if s['type'] in (14,15,48))
        data['cases'].append(dict(kind=k,seed=r['source']['seed'],sourceSha256=before['sha256'],terminalSha256=end['sha256'],traceSha256=r['traceSha256'],sourceSeeds=before['seeds'],roster=r['source']['roster'],deck=r['source']['deck'],nativeSpawnTick=r['firstWave20']['tick'],nativeWave20ByType={NAMES[i]:n for i,n in sorted(spawn.items())},initialPreviewCount=len(before['previewActors']),terminalPreviewCount=len(end['previewActors']),rawPeakIncludingPreview=t['peak'],terminalTick=end['tick'],nativeNextStageCounter=end['nextStageCounter'],outcome=t['outcome'],flags=t['flags'],combatRemaining=[{key:z[key] for key in ('type','row','hp','phase','fromWave')} for z in end['combatActors']],missingInitialLayers=missing,terminalPlants=end['plants'],terminalLadders=end['ladders'],initialSun=before['sun'],terminalSun=end['sun'],wallet=t['money'],acks=acks,queued=ops,collector={v:r['collector'][v] for v in ('attempted','collected','byType','skippedBusy','enabled')},newNativePlants=r['nativePlantEvents'],nativeRemoved=r['nativeRemovedEvents'],observedFrames=r['frames'],hostStop=r['hostStop'],freezeEvents=r['nativeFreeze']))
    short=json.loads((a.short_dir/'proof.json').read_text());short_source=FogReader(a.short_dir/'source'/'isolated/docs/userdata/game1_14.dat').parse()
    assert short['sourceSha256']==short_source['sha256'] and short['traceSha256']==sha(a.short_dir/'run'/'trace.log')
    assert from_fe_board(short_source)==f and all(s['active'] and not s['refreshing'] and s['refreshTime']==s['refreshCounter']==0 for s in short_source['seeds'])
    assert len(short['acks'])==3 and short['host']['requests']==short['host']['receipts']==3 and short['freeze'] and short['crater'] and short['crater'][0]['countdown']==18000
    short['initialPreviewCount']=len(short_source['previewActors']);short['freezeCombatLowerBound']=short['freeze'][0]['frozen']-len(short_source['previewActors']);assert short['freezeCombatLowerBound']>0
    data['separateShortProof']=short
    print(json.dumps(data,sort_keys=True,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
