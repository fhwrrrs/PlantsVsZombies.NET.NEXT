"""Read-only exact Board serialization verification for the isolated FE saves.
Extends the earlier source-derived reader. No private user files, no mutation.
"""
import collections,hashlib,json,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'CobLateTrace'))
from board_cells import Reader

class FogReader(Reader):
    def grid_item(self):
        dead=self.boolean();self.skip(8);counter=self.i();self.i();kind=self.i();col=self.i()+1;row=self.i()+1;self.boolean()
        self.skip(self.count()*12);self.skip(32)
        return dict(type=kind,row=row,col=col,counter=counter,dead=dead)
    def plant(self):
        ident,row=self.game_object();self.string();self.skip(9);seed=self.i();imit=self.i();self.boolean()
        self.skip(4);self.boolean();self.skip(8);dead=self.boolean();self.skip(20);self.boolean();self.boolean();asleep=self.boolean();self.skip(8)
        for _ in range(5):
            if self.boolean():self.skip(20)
        self.skip(24);col=self.i();hp=self.i();maxhp=self.i();self.skip(36);squished=self.boolean();self.skip(36)
        return dict(id=ident,row=row+1,col=col+1,type=seed,imitator=imit,hp=hp,maxhp=maxhp,asleep=asleep,dead=dead,squished=squished)
    def projectile(self):
        self.game_object();self.skip(28);self.boolean();self.skip(20);self.boolean();self.skip(48)
    def seed(self):
        self.game_object();active=self.boolean();imit=self.i();index=self.i();self.skip(4);seed=self.i();count=self.i();refreshing=self.boolean();time=self.i();self.skip(16)
        return dict(slot=index+1,type=seed,imitator=imit,active=active,refreshing=refreshing,refreshTime=time,refreshCounter=count)
    def zombie(self):
        ident,row=self.game_object();typ=self.i();self.boolean();wave=self.i()
        self.skip(16);self.boolean();hp=self.i();self.skip(28);self.boolean();self.skip(4);self.boolean();self.skip(8)
        self.skip(20);self.skip(8);self.boolean();self.boolean();self.skip(8);self.boolean();freeze=self.i();self.boolean();self.boolean();self.boolean();self.skip(8);self.boolean();self.boolean();self.skip(16);self.boolean();self.skip(24);self.skip(24);self.boolean();self.skip(16);self.boolean();self.skip(8);self.boolean();self.skip(8);self.skip(16);self.i();phase=self.i();self.skip(16);self.string();self.skip(9);self.boolean();self.boolean();self.boolean();self.boolean()
        return dict(id=ident,row=row+1,type=typ,fromWave=wave,hp=hp,freeze=freeze,phase=phase)
    def parse(self):
        self.i();scene=self.i();self.i();self.boolean();self.boolean();self.skip(16);self.boolean();self.array(2,1);self.skip(4);self.boolean();self.skip(8);self.array(1,1);self.skip(20);self.array(1);self.skip(16);self.boolean();self.skip(4);stage=self.i();self.skip(4)
        self.skip(20)
        for _ in range(self.count()):self.coin()
        self.skip(8);wave=self.i();self.game_object();self.skip(20);self.boolean();self.boolean();self.skip(8);self.boolean();self.skip(4);self.boolean();self.boolean();self.skip(32)
        self.array(2);self.array(2);self.array(3);grid=[self.grid_item() for _ in range(self.count())]
        self.array(2);self.array(1,1);self.skip(8);self.array(1);self.array(1);self.skip(4);self.boolean();self.boolean();self.skip(16)
        for _ in range(self.count()):self.skip(54)
        self.boolean();self.boolean();self.skip(4);self.string();tick=self.i();self.skip(8);self.boolean();self.boolean();next_stage=self.i();self.skip(8);self.boolean();self.skip(4);self.boolean();self.boolean();self.boolean()
        plants=[self.plant() for _ in range(self.count())]
        self.skip(24)
        for _ in range(self.count()):self.projectile()
        self.skip(4);self.skip(self.count(6)*16);self.skip(4);self.boolean();self.game_object();self.skip(8);tag=self.i()
        if tag!=-0x53420A:raise ValueError('expected ten-slot versioned fixture')
        seeds=[]
        for _ in range(9):
            if not self.boolean():raise ValueError('missing native seed')
            seeds.append(self.seed())
        self.skip(16);sun=self.i();self.boolean();self.skip(20);self.array(1);self.array(1,1);self.skip(16)
        zombies=[self.zombie() for _ in range(self.count())]
        n,m=self.i(),self.i()
        if(n,m)!=(100,50):raise ValueError(f'bad wave array at {self.pos}: {(n,m)}')
        waves=[self.i() for _ in range(n*m)];w20=waves[19*m:20*m]
        if self.i()!=tag:raise ValueError('bad tenth packet tag')
        seeds.append(self.seed())
        if self.i()!=777 or self.pos!=len(self.data):raise ValueError('native board terminator mismatch')
        # Dead entries aren't serialized by Zombie.SaveToFile; native dying phases
        # are explicit. Exclude original UI/cutscene sources -2/-3.
        combat=[z for z in zombies if z['fromWave'] not in(-2,-3) and z['phase'] not in(1,2,3)]
        art=[z for z in zombies if z['fromWave'] in(-2,-3) and z['phase'] not in(1,2,3)]
        live=[p for p in plants if not p['dead'] and not p['squished'] and p['hp']>0]
        live=sorted(({k:v for k,v in p.items() if k in ('row','col','type','imitator','hp','asleep')} for p in live),key=lambda p:(p['row'],p['col'],p['type']))
        return dict(scene=scene,stage=stage,wave=wave,tick=tick,nextStageCounter=next_stage,sun=sun,plants=live,ladders=sorted(f"{g['row']},{g['col']}" for g in grid if g['type']==3 and not g['dead']),seeds=seeds,nativeWave20=dict(sorted(collections.Counter(w20).items())),combatActors=combat,previewActors=art,sha256=hashlib.sha256(self.data).hexdigest())

def main():
    if len(sys.argv)!=2:raise SystemExit('usage: inspect_save.py isolated-fixture.dat')
    print(json.dumps(FogReader(sys.argv[1]).parse(),sort_keys=True,indent=2))
if __name__=='__main__':main()
