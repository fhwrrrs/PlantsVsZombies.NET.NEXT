"""Bounded data-only roundtrip and rejection tests for exact documented FE scope."""
import base64,dataclasses,hashlib,json,re,sys,zlib
from pathlib import Path
from formation_codec import decode,from_fe_board
from website_codec import from_website,to_website
HERE=Path(__file__).resolve().parent

def main():
    code=(HERE/'fe-toolkit.txt').read_text().strip();web=(HERE/'fe-website.txt').read_text().strip();f=decode(code)
    assert f.scene==3 and f.rake==0 and f.encode()==code and from_website(web)==f and from_website(to_website(f))==f
    assert sum(c.plant is not None for c in f.cells)==32 and sum(c.base==1 for c in f.cells)==12 and sum(c.pumpkin for c in f.cells)==20 and sum(c.ladder for c in f.cells)==sum(c.pumpkinImitator for c in f.cells)==4
    observed=json.loads((HERE/'observed.json').read_text());assert observed['formation']==f.canonical() and observed['rfc1437Code']==code
    native=json.loads((HERE/'website-native-proof.json').read_text());exact=native['nativeText']
    assert native['exactNativeOutput'] and native['reimportStable'] and native['gridCount']==54 and native['objects']==68 and not native['exceptions']
    assert hashlib.sha256(exact.encode()).hexdigest()==native['sha256NativeText']
    assert to_website(f)==exact and from_website(exact).encode()==code and from_website(exact).canonical()==f.canonical()
    assert exact.rstrip()==web and observed['localReplicaVerification']==native
    compact=re.sub(r'(30 [1-6] [1-9] 0 0 0 1)\s+0 \d+ \d+',r'\1 ',exact);assert from_website(compact)==f
    assert all(native['ladderCoordinates'][cell]==expected for cell,expected in [('2_2',[160,160,0]),('2_3',[240,160,0]),('5_2',[160,415,0]),('5_3',[240,415,0])])
    for c in observed['cases']:
        assert c['sourceSha256'] and c['nativeWave20ByType'] and sum(c['nativeWave20ByType'].values())==50
    bad=[lambda:decode('bad'),lambda:decode(code+'='),lambda:decode('!'+code[1:]),lambda:decode(base64.b64encode(bytes(x^84 for x in (zlib.compress(b'\0'*110)+bytes([3])))).decode()),lambda:from_website(web+',30 2 2 0 0 0 1 '),lambda:from_website(web.replace('0 0 0 1 ','0 0 0 2 ',1)),lambda:to_website(dataclasses.replace(f,scene=2)),lambda:from_website(web.replace('1,','4,',1)),lambda:from_website(web+',FF 1 1 0 0 0 1'),lambda:from_website(exact.replace('0 160 160','0 161 160',1)),lambda:from_website(exact.replace('0 240 415','0 240 416',1)),lambda:from_website(exact.replace('0 160 160','1 160 160',1)),lambda:from_website(exact.replace('0 160 160','0 160',1)),lambda:from_website(exact.replace('0 160 160','0 160 160 99',1)),lambda:from_website(exact.replace('0 160 160','0 160.0 160',1)),lambda:from_website(exact.replace('2C 1 1 0 0 0 1 ','2C 1 1 0 0 0 1 0 80 75',1))]
    for fn in bad:
        try:fn()
        except ValueError:pass
        else:raise AssertionError('unsupported/invalid code was silently accepted')
    print('PASS exact 54-cell RFC1437/web layout, four game readback evidence summaries, 16 invalid-input cases (including native XY/transform)')
if __name__=='__main__':main()
