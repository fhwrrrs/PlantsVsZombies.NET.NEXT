"""Resource-free wire tests. All fixture states below are synthetic, never user saves."""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

BASE=Path(__file__).resolve().parents[1]
TOOL=BASE/"pvz_save.py"
sys.path.insert(0,str(BASE))
import pvz_save as impl


def int32(*items):
    return struct.pack("<"+"i"*len(items),*items)


def pc_wire(profile_id=1, name=b"WireTest", level=7, coins=43, pool_flags=12, aq_trophies=1):
    # Deliberately independent of the CLI writer. PC user file is 205 signed words
    # with no potted plants; PC index has unsigned count and ASCII length.
    idx=struct.pack("<IHH",14,1,len(name))+name+struct.pack("<II",5,profile_id)
    records=[0]*100
    records[12]=pool_flags
    records[22]=aq_trophies
    records[23]=2  # Beghouled Twist moved one slot in .NET.
    purchases=[0]*80
    purchases[21]=1
    after=[35,25,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0]
    user=int32(12,level,coins,0,*records,*purchases,*after,0)
    assert len(user)==820
    return idx,user


def fixture(path, profile_id=1, name=b"WireTest"):
    path.mkdir()
    idx,user=pc_wire(profile_id=profile_id,name=name)
    (path/"users.dat").write_bytes(idx)
    (path/f"user{profile_id}.dat").write_bytes(user)
    return idx,user


def replace_i(raw,offset,value):
    return raw[:offset]+int32(value)+raw[offset+4:]


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.pc=self.root/"input-pc"
        self.idx,self.user=fixture(self.pc)

    def run_cli(self,*args,fail=None):
        proc=subprocess.run([sys.executable,"-B",str(TOOL),*map(str,args)],text=True,capture_output=True,check=False)
        if fail:
            self.assertEqual(proc.returncode,2,(proc.stdout,proc.stderr))
            self.assertIn(fail,proc.stderr)
            return None
        self.assertEqual(proc.returncode,0,(proc.stdout,proc.stderr))
        return json.loads(proc.stdout)

    def output_net(self):
        out=self.root/"net-new"
        self.run_cli("convert","--from","pc",self.pc,"--output",out)
        return out/"userdata"

    def test_real_cli_nonzero_round_trip(self):
        n=self.output_net()
        # Independent offsets in official .NET PlayerInfo.SaveDetails prefix:
        # flag/coins/DateTime/volumes/tutorial flags/tutorial message => records length at 56.
        detail=(n/"user1.dat").read_bytes()
        self.assertEqual(struct.unpack_from("<i",detail,56)[0],200)
        self.assertEqual(struct.unpack_from("<i",detail,60+12*4)[0],12) # Pool Endless unchanged.
        self.assertEqual(struct.unpack_from("<i",detail,60+121*4)[0],1) # Zombiquarium enum 122.
        self.assertEqual(struct.unpack_from("<i",detail,60+22*4)[0],2) # Beghouled Twist enum 23.
        self.assertEqual(struct.unpack_from("<i",detail,60+23*4)[0],0)
        inspected=self.run_cli("inspect","--format","net",n)
        self.assertEqual(inspected["profiles"],[{"id":1,"level":7,"coins":43,"potted_plants":0,"pool_endless_record_flags":12}])
        back=self.root/"pc-back"
        self.run_cli("convert","--from","net",n,"--output",back)
        self.assertEqual((back/"userdata/users.dat").read_bytes(),self.idx)
        self.assertEqual((back/"userdata/user1.dat").read_bytes(),self.user)

    def test_real_fixture_from_csharp_serializer_if_supplied(self):
        src=BASE/"tests/fixtures/net-virgin"
        self.assertTrue(src.is_dir(),"missing non-private game-writer fixture")
        known={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in src.iterdir()}
        self.assertEqual(known,{"users.dat":"aff204031aa3ea15e7bc6066b1d0fb01dc7d5073d8279ef8383e567d5bc97b42",
                                "user1.dat":"f226ef6554515fd011310b07165f2954bf3b2b2ea5d008be64dffdeac0e0cd52"})
        out=self.root/"pc-from-dotnet"
        report=self.run_cli("convert","--from","net",src,"--output",out)
        self.assertEqual(report["input_zero_padding"],{"users.dat":227,"user1.dat":671})
        self.assertEqual(report["pc_active_profile_manual_selection"],"AstraWire")
        back=self.root/"real-again"
        self.run_cli("convert","--from","pc",out/"userdata","--output",back)
        for n,padding in report["input_zero_padding"].items():
            before=(src/n).read_bytes()
            self.assertEqual((back/"userdata"/n).read_bytes(),before[:len(before)-padding])

    def test_dry_run_existing_dir_links_and_truncation(self):
        locked=self.root/"must-stay"
        locked.mkdir()
        (locked/"existing").write_text("untouched")
        self.assertFalse(self.run_cli("convert","--from","pc",self.pc,"--output",locked,"--dry-run")["wrote_files"])
        self.assertEqual(sorted(p.name for p in locked.iterdir()),["existing"])
        self.run_cli("convert","--from","pc",self.pc,"--output",locked,fail="will not overwrite")
        symlink=self.root/"symlink"
        symlink.symlink_to(locked,target_is_directory=True)
        self.run_cli("convert","--from","pc",self.pc,"--output",symlink,fail="will not overwrite")
        self.run_cli("convert","--from","pc",self.pc,"--output",self.pc/"sub",fail="must not contain")
        f=self.pc/"user1.dat"
        f.write_bytes(self.user[:-1])
        self.run_cli("convert","--from","pc",self.pc,"--dry-run",fail="truncated")
        f.unlink()
        f.symlink_to(self.pc/"users.dat")
        self.run_cli("convert","--from","pc",self.pc,"--dry-run",fail="symbolic links")

    def test_index_version_duplicates_mismatch_record_lengths(self):
        p=self.pc/"users.dat"
        p.write_bytes(replace_i(self.idx,0,15))
        self.run_cli("convert","--from","pc",self.pc,"--dry-run",fail="index version")
        p.write_bytes(self.idx[:4]+struct.pack("<H",2)+self.idx[6:]+self.idx[6:])
        self.run_cli("convert","--from","pc",self.pc,"--dry-run",fail="duplicate profile IDs")
        p.write_bytes(self.idx)
        dst=self.output_net()
        f=dst/"user1.dat"
        b=f.read_bytes()
        f.write_bytes(replace_i(b,56,201))
        self.run_cli("convert","--from","net",dst,"--dry-run",fail="required count 200")
        f.write_bytes(b+b"\x11")
        self.run_cli("convert","--from","net",dst,"--dry-run",fail="possibly stale data")
        f.write_bytes(b+b"\0"*12)
        self.assertEqual(self.run_cli("convert","--from","net",dst,"--dry-run")["input_zero_padding"]["user1.dat"],12)

    def test_exclusive_unknown_records_and_malformed_inputs(self):
        f=self.pc/"user1.dat"
        f.write_bytes(replace_i(self.user,16+99*4,1))
        self.run_cli("convert","--from","pc",self.pc,"--dry-run",fail="edition-exclusive mode IDs")
        f.write_bytes(replace_i(self.user,416+20*4,3))
        self.run_cli("convert","--from","pc",self.pc,"--dry-run",fail="edition-specific clock data")
        f.write_bytes(replace_i(self.user,816,1)+b"\0"*88)
        self.run_cli("convert","--from","pc",self.pc,"--dry-run",fail="garden plants")
        f.write_bytes(replace_i(self.user,0,11))
        self.run_cli("convert","--from","pc",self.pc,"--dry-run",fail="PC detail version")
        f.write_bytes(self.user)
        dst=self.output_net()
        f=dst/"user1.dat"
        b=f.read_bytes()
        # .NET-only fields must never be silently dropped. Verify opt-in archival, not active PC metadata.
        f.write_bytes(replace_i(b,1,43))
        self.run_cli("convert","--from","net",dst,"--dry-run",fail="money_spent")
        archived=self.run_cli("convert","--from","net",dst,"--dry-run","--archive-net-metadata")
        self.assertEqual(archived["net_metadata_archived_not_in_pc_game"],{"user1.dat":{"money_spent":43}})
        f.write_bytes(b[:874]+b"\x02"+b[875:])
        self.run_cli("convert","--from","net",dst,"--dry-run",fail="Refused")  # corrupt guarded layout
        f.write_bytes(b[:881]+b"")  # explicit truncation
        self.run_cli("convert","--from","net",dst,"--dry-run",fail="truncated")

    def test_multiple_choices_and_case_collisions(self):
        p=self.pc/"users.dat"
        idx2,user2=pc_wire(profile_id=2,name=b"Another")
        p.write_bytes(self.idx[:4]+struct.pack("<H",2)+self.idx[6:]+idx2[6:])
        (self.pc/"user2.dat").write_bytes(user2)
        self.run_cli("convert","--from","pc",self.pc,"--dry-run",fail="--active-profile NAME")
        report=self.run_cli("convert","--from","pc",self.pc,"--dry-run","--active-profile","Another")
        self.assertEqual(report["dotnet_active_profile"],"Another")
        idx2,_=pc_wire(profile_id=2,name=b"wIREtEST")
        p.write_bytes(self.idx[:4]+struct.pack("<H",2)+self.idx[6:]+idx2[6:])
        self.run_cli("convert","--from","pc",self.pc,"--dry-run",fail="case-insensitive")

    def test_snapshot_is_never_written(self):
        path=self.pc/"game1_13.dat"
        path.write_bytes(b"not a converted game")
        target=self.root/"no-bogus-output"
        self.run_cli("convert","--from","pc",self.pc,"--output",target,fail="not converted")
        self.assertFalse(target.exists())
        result=self.run_cli("convert","--from","pc",self.pc,"--output",target,"--profiles-only")
        self.assertEqual(result["snapshots_not_converted"],[path.name])
        self.assertFalse((target/"userdata"/path.name).exists())
        self.assertEqual(path.read_bytes(),b"not a converted game")
        (self.pc/"game2_13.dat").write_bytes(b"orphan")
        self.run_cli("convert","--from","pc",self.pc,"--dry-run","--profiles-only",fail="orphan snapshot")

    def test_synthetic_snapshot_prefixes_are_read_only(self):
        b=bytearray(0x564C)
        struct.pack_into("<i",b,0x5564-0x164,20)
        struct.pack_into("<i",b,0x557c-0x164,10)
        chal=bytearray(0xBC)
        struct.pack_into("<i",chal,0x6C,2)
        prefix=struct.pack("<5I",12,0xFEEDDEAD,2,0xB7EFF6A8,len(b))
        block=lambda x:int32(len(x))+x
        tails=b"".join(block(z) for z in (bytes(76),bytes(44),bytes(796),bytes(848),chal,bytes(76)))
        file=self.root/"game1_13.dat"
        file.write_bytes(prefix+b+bytes(12*16)+tails+struct.pack("<I",0xFEEDDEAD))
        got=self.run_cli("inspect","--format","pc",file)
        self.assertEqual((got["current_wave"],got["survival_stage_zero_based"],got["mode_name"]),(10,2,"Pool Endless"))
        self.assertFalse(got["convertible"])
        # Handcraft only the .NET prefix, which is explicitly not a complete fixture.
        prefix=int32(0,3,0)+b"\x01\x01"+int32(2,0,0,0)+b"\0"
        challenge=int32(9,6)+bytes(54)+int32(0)+b"\x00"+int32(0,0,3)+bytes(3)+int32(0,0,0,0,0,6)+bytes(24)+int32(0,0,0,0)+b"\x00"+int32(0,3,0)
        file.write_bytes(prefix+challenge)
        got=self.run_cli("inspect","--format","net",file)
        self.assertEqual(got["survival_stage_zero_based"],3)
        self.assertIn("prefix ONLY",got["validation"])
        self.assertFalse(got["convertible"])


if __name__=="__main__":
    unittest.main(verbosity=2)
