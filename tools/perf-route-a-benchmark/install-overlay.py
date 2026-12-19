#!/usr/bin/env python3
"""Install the private QA overlay into a fresh extracted tree. Fail if source drifts."""
from pathlib import Path
import argparse, shutil

ap=argparse.ArgumentParser()
ap.add_argument("tree",type=Path)
args=ap.parse_args()
root=args.tree

def edit(rel, edits):
    p=root/rel
    data=p.read_bytes()
    txt=data.decode("utf-8")
    # Preserve original BOM and CRLF/LF style where present.
    prefix_crlf=b'\r\n' in data
    if prefix_crlf: txt=txt.replace('\r\n','\n')
    for a,b in edits:
        n=txt.count(a)
        if n != 1: raise SystemExit(f"{rel}: anchor count {n}: {a!r}")
        txt=txt.replace(a,b,1)
    if prefix_crlf: txt=txt.replace('\n','\r\n')
    p.write_bytes(txt.encode("utf-8"))

# This overlay is applied only to the separate benchmark export, never the ordinary project build.
path=root/'Lawn_PCGL/PlantsVsZombies.cs'
raw=path.read_bytes().decode('utf-8')
head=raw.index('        static int Main()')
tail=raw.index('        static object[] ParseCommandLineArguments()',head)
assert head<tail and 'game.Run();' in raw[head:tail]
path.write_bytes((raw[:head]+'        static int Main(string[] args) => Lawn.PerfLauncher.Run(args);\n\n'+raw[tail:]).encode('utf-8'))

path=root/'Lawn_PCGL/Main.cs'
raw=path.read_bytes().decode('utf-8')
anchor=raw.index('LawnMod.IronPyInteractive.PyHub.CustRoot')
begin=raw.rindex('#if LAWNMOD',0,anchor)
end=raw.index('#endif',anchor)+len('#endif')
assert 'LawnMod.IronPyInteractive.Serve();' in raw[begin:end]
path.write_bytes((raw[:begin]+'// The isolated benchmark never initializes third-party scripts or the interactive console.'+raw[end:]).encode('utf-8'))

edit('Lawn_PCGL/Main.cs',[
('            HandleInput(gameTime);\n            GlobalStaticVars.gSexyAppBase.UpdateApp();',
 '''            Lawn.PerfLevel.BeforeHost(GlobalStaticVars.gSexyAppBase as Lawn.LawnApp);
            long qaUpdate = Lawn.PerfLevel.Stamp(true);
            long qaInput = Lawn.PerfLevel.Stamp();
            HandleInput(gameTime);
            Lawn.PerfLevel.Stop("Input", qaInput);
            GlobalStaticVars.gSexyAppBase.UpdateApp();
            Lawn.PerfLevel.Stop("Update", qaUpdate);
            if (Lawn.PerfLevel.AfterHost()) { base.Exit(); return; }'''),
('        protected override void Draw(GameTime gameTime)\n        {',
 '        protected override void Draw(GameTime gameTime)\n        {\n            long qaDraw = Lawn.PerfLevel.BeginDraw();'),
('            lock (ResourceManager.DrawLocker)\n            {\n                base.GraphicsDevice.Clear(Color.Black);',
 '            long qaLock = Lawn.PerfLevel.Stamp();\n            lock (ResourceManager.DrawLocker)\n            {\n                Lawn.PerfLevel.Stop("DrawLockWait", qaLock);\n                base.GraphicsDevice.Clear(Color.Black);'),
('                base.Draw(gameTime);\n            }\n        }',
 '''                base.Draw(gameTime);
            }
            Lawn.PerfLevel.Stop("DrawCPU", qaDraw);
            Lawn.PerfLevel.Rendered(qaDraw);
            Lawn.PerfLevel.AfterDraw(GraphicsDevice);
        }
        protected override void EndDraw()
        {
            long qaPresent = Lawn.PerfLevel.Stamp(true);
            base.EndDraw();
            Lawn.PerfLevel.Stop("PresentCPU", qaPresent);
        }''')])

edit('Lawn_Shared/Lawn/Board/Board.cs',[
('            mApp.mEffectSystem.Update();','            long qaEffects = PerfLevel.Stamp();\n            mApp.mEffectSystem.Update();\n            PerfLevel.Stop("Effects", qaEffects);'),
('        public void UpdateGameObjects()//3update\n        {','        public void UpdateGameObjects()//3update\n        {\n            long qaPlants = PerfLevel.Stamp();'),
('            count = mZombies.Count;\n            for (int j = 0; j < count; j++)',
 '            PerfLevel.Stop("Plants", qaPlants);\n            long qaZombies = PerfLevel.Stamp();\n            count = mZombies.Count;\n            for (int j = 0; j < count; j++)'),
('            count = mProjectiles.Count;\n            for (int k = 0; k < count; k++)',
 '            PerfLevel.Stop("Zombies", qaZombies);\n            long qaProjectiles = PerfLevel.Stamp();\n            count = mProjectiles.Count;\n            for (int k = 0; k < count; k++)'),
('                    projectile.Update();\n                }\n            }\n            Coin coin = null;',
 '                    projectile.Update();\n                }\n            }\n            PerfLevel.Stop("Projectiles", qaProjectiles);\n            Coin coin = null;'),
('        public void DrawGameObjects(Graphics g)\n        {',
 '        public void DrawGameObjects(Graphics g)\n        {\n            long qaCollect = PerfLevel.Stamp();'),
('            if (Board.needToSortRenderList)\n            {',
 '            PerfLevel.Stop("RenderCollect", qaCollect, value:num);\n            PerfLevel.DrawItems(num);\n            long qaSort = PerfLevel.Stamp();\n            if (Board.needToSortRenderList)\n            {'),
('            SortZombieRowLists();',
 '            PerfLevel.Stop("RenderSort", qaSort, value:num);\n            long qaRows = PerfLevel.Stamp();\n            SortZombieRowLists();\n            PerfLevel.Stop("RowSort", qaRows);\n            long qaRender = PerfLevel.Stamp();'),
])

p=root/'Lawn_Shared/Lawn/Board/Board.cs'
text=p.read_bytes().decode('utf-8')
idx=text.index('public void DrawGameObjects')
import re
end=re.search(r'\n        (public|private|internal|protected) ',text[idx+12:])
limit=idx+12+end.start()
brace=text.rfind('        }',idx,limit)
assert brace>idx
line_break='\r\n' if '\r\n' in text else '\n'
text=text[:brace]+'            PerfLevel.Stop("RenderDraw", qaRender);'+line_break+text[brace:]
p.write_bytes(text.encode('utf-8'))

p=root/'Lawn_Shared/Lawn/Projectile/Projectile.cs'
txt=p.read_bytes().decode('utf-8').replace('\r\n','\n')
m=re.search(r'^        (?:public|private) void DoImpact\(Zombie [A-Za-z0-9_]+\)\n        \{',txt,re.M)
if not m: raise SystemExit("Could not locate production projectile impact.")
edit(str(p.relative_to(root)),[(m[0],m[0]+'\n            if (theZombie != null) PerfLevel.Hit(this);')])

edit('Lawn_Shared/Sexy/Graphics/PrimitiveBatch.cs',[
('            if (texture == null)\n            {\n                device.DrawUserIndexedPrimitives<VertexPositionColor>',
 '            long qaSubmit = Lawn.PerfLevel.BatchStamp();\n            if (texture == null)\n            {\n                device.DrawUserIndexedPrimitives<VertexPositionColor>'),
('            positionInBuffer = 0;\n            positionInIndexBuffer = 0;\n            primitiveCount = 0;\n        }',
 '            Lawn.PerfLevel.BatchSubmitted(qaSubmit);\n            positionInBuffer = 0;\n            positionInIndexBuffer = 0;\n            primitiveCount = 0;\n        }')])

edit('Lawn_Shared/Lawn/System/Save/GlobalMembersSaveGame.cs',[
('                    if (!board.SaveToFile(buffer))','                    long qaSerial = PerfLevel.Stamp(true);\n                    long qaAllocated = PerfLevel.AllocationStamp();\n                    if (!board.SaveToFile(buffer))'),
('                    byte[] snapshot = buffer.GetWrittenBytes();\n                    store.Write(source, snapshot);',
 '''                    PerfLevel.Stop("Serialize", qaSerial, true, (int)source);
                    PerfLevel.SerializeAllocated(qaAllocated, qaSerial);
                    long qaCopy = PerfLevel.Stamp(true);
                    byte[] snapshot = buffer.GetWrittenBytes();
                    PerfLevel.Stop("CopyBytes", qaCopy, true, snapshot.Length);
                    store.Write(source, snapshot);''')])

edit('Lawn_Shared/Lawn/System/Save/BoardSaveStore.cs',[
('                        output.Write(bytes);\n                        output.Flush(flushToDisk: true);',
 '''                        long qaWrite = PerfLevel.Stamp(true);
                        output.Write(bytes);
                        PerfLevel.Stop("SaveWrite", qaWrite, true, bytes.Length);
                        long qaFlush = PerfLevel.Stamp(true);
                        output.Flush(flushToDisk: true);
                        PerfLevel.Stop("SaveFlush", qaFlush, true, bytes.Length);'''),
('                File.Move(temp, target, overwrite: true);',
 '''                long qaRename = PerfLevel.Stamp(true);
                File.Move(temp, target, overwrite: true);
                PerfLevel.Stop("SaveRename", qaRename, true, bytes.Length);''')])
for name in ("PerfLevel.cs", "PerfLauncher.cs"):
    shutil.copyfile(Path(__file__).parent / "src" / name, root/"Lawn_PCGL"/name)
