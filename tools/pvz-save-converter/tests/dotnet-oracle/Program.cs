// Test oracle, not a save converter. Marshals no game objects and never touches real player folders.
// Only the graphics/audio UI host is bypassed; AddProfile/Save/Load/LoadDetails are the original methods.
using System;
using System.IO;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using Lawn;
using Sexy;

class Oracle {
  static void Check(bool ok, string message){if(!ok) throw new InvalidDataException(message);}
  static void Main(string[] args) {
    if (args.Length!=2 || (args[0]!="create" && args[0]!="check" && args[0]!="check-nonzero")) throw new ArgumentException("create|check /absolute/isolated-test-root");
    var root=Path.GetFullPath(args[1]); string data=Path.Combine(root,"docs","userdata");
    if (args[0]=="create" && Directory.Exists(root)) throw new IOException("Refusing to write into an existing directory.");
    if (args[0]=="create") Directory.CreateDirectory(root);
    var app=(LawnApp)RuntimeHelpers.GetUninitializedObject(typeof(LawnApp));
    GC.SuppressFinalize(app); // app has no graphics/audio resources in this test
    typeof(SexyAppBase).GetField("applicationStoragePath").SetValue(app,root);
    app.saveStateLock=new object();
    GlobalStaticVars.gSexyAppBase=app;
    var mgr=new ProfileMgr();
    if(args[0]=="create"){
      var player=mgr.AddProfile("AstraWire");
      Check(ReferenceEquals(player,mgr.AddProfile("AstraWire")), "duplicate handling");
      // Set the backing for the active profile only: its public setter invokes the absent audio subsystem.
      typeof(LawnApp).GetField("_playerInfo",BindingFlags.Instance|BindingFlags.NonPublic).SetValue(app,player);
      mgr.Save();
      Check(File.Exists(Path.Combine(data,"users.dat")) && File.Exists(Path.Combine(data,"user1.dat")), "serializer did not write both files");
    }
    var reloaded = new ProfileMgr(); reloaded.Load();
    var p=reloaded.GetAnyProfile();
    Check(reloaded.GetNumProfiles()==1 && p!=null, "ProfileMgr.Load/GetAnyProfile");
    Check(p.LoadDetails(), "PlayerInfo.LoadDetails");
    if(args[0]=="check-nonzero"){
      Check(p.mName=="WireTest" && p.mLevel==7 && p.mCoins==43, "nonzero scalars");
      Check(p.mChallengeRecords[12]==12 && p.mChallengeRecords[121]==1 && p.mChallengeRecords[22]==2 && p.mPurchases[21]==1, "nonzero records");
    } else {
      Check(p.mName=="AstraWire" && p.mId==1 && p.mLevel==1,"default profile");
    }
    Console.WriteLine($"profile-read-ok machine={RuntimeInformation.ProcessArchitecture}, littleEndian={BitConverter.IsLittleEndian}, id={p.mId}, level={p.mLevel}, name={p.mName}");
  }
}
