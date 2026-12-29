#if PVZ_MACHINE_CONTROL && PVZ_AVZ_PRIVATE_COMPAT
using System;
using System.Collections.Generic;
using System.Security.Cryptography;

namespace Lawn.MachineControl;

// Pure bounded storage, deliberately disconnected from GameBridge and saves.
// The future trusted native caller must obtain the actual normal-save bytes and
// success receipt from BoardSaveStore and enforce the fresh isolated profile.
// No ordinary/AI construction path; no filesystem, game state or restore call.
internal sealed class LegacyNamedHistory
{
    internal const string Abi="private-native-exact-legacy-history-v1";
    internal const string Shallow="7fd5374bc2fdc926199e6dc2e47f026a7871dbd9a6eaf29fd21a93f9412a7568";
    private const int Maximum=4*1024*1024;
    internal sealed record Ticket(string Pin,int Generation,int Sequence,int Profile,int Mode,int Flag,int Key,int Slot,bool Initial);
    internal sealed record Stamp(long Board,int Round,int Wave,int Waves,int Flags,int Tick);
    internal sealed record Entry(Ticket Ticket,Stamp Stamp,string Sha,int Size);
    internal sealed record NormalLoaded(int Profile,int Mode,int Generation,Stamp Stamp,string Sha,bool Success);
    internal sealed record NaturalNormalWritten(int Profile,int Mode,int Generation,Stamp Stamp,string Sha,int Countdown,bool Success);
    private sealed record Stored(Entry Meta,byte[] Bytes);
    private readonly Stored[] slots;
    private Ticket pending;
    private Stamp previous;
    private int sequence;
    private bool stopped;
    internal string Pin {get;}
    internal int Profile {get;}
    internal int Mode {get;}
    internal int Generation {get;}
    internal int Capacity=>slots.Length;
    internal int Count=>sequence;

    internal LegacyNamedHistory(string pin,int profile,int mode,int generation,bool explicitPrivateFixture)
    {
        int expectedMode=pin switch {
            "a30e03a8fd32150aad6fb4787c713769f618868228a0636f2320f8d021f6e516"=>14,
            "4cb4999ac5f5fc38edc2802ce62c2b33c32d965f01f0f6c1eb269dae6d635711"=>15,
            "4bbde52f6d0815bad5a5222ccae34434778ebe50f6d14bb2bc3a91d05928abb1"=>13,
            Shallow=>13,
            "2572f602f40b40ebe57799efe7c99e4b52cf5445807843a69940a7c79eeadda2"=>13,
            _=>-1};
        if(!explicitPrivateFixture||profile<=0||generation<=0||expectedMode<0||mode!=expectedMode)
            throw new ArgumentException("exact-history-private-identity");
        Pin=pin;Profile=profile;Mode=mode;Generation=generation;
        slots=new Stored[pin==Shallow?6:5];
    }

    private int SlotFor(int key)=>key switch {0=>0,2=>1,4=>2,6=>3,8=>4,-2 when Pin==Shallow=>5,_=>-1};
    internal Ticket Plan(int flag)
    {
        if(stopped||pending!=null)throw new InvalidOperationException("exact-history-plan-state");
        int initial=Pin==Shallow?-2:Pin=="4bbde52f6d0815bad5a5222ccae34434778ebe50f6d14bb2bc3a91d05928abb1"?2020:0;
        // No rearm following restore. The admitted unbranched history changes
        // only +2 per successful native round. The host validates original
        // callback state independently; this guards native plan drift too.
        if((long)flag!=(long)initial+2L*sequence)throw new ArgumentException("exact-history-flag-sequence");
        int key=flag%10,slot=SlotFor(key);
        if(slot<0)throw new ArgumentException("exact-history-signed-key");
        pending=new Ticket(Pin,Generation,checked(sequence+1),Profile,Mode,flag,key,slot,sequence==0);
        return pending;
    }

    internal Entry CaptureInitial(Ticket plan,NormalLoaded load,ReadOnlySpan<byte> normalBytes)
    {
        if(plan==null||!plan.Initial||load==null||!load.Success||load.Profile!=Profile||load.Mode!=Mode||load.Generation!=Generation)
            throw new ArgumentException("exact-history-initial-normal-load");
        return Capture(plan,load.Stamp,normalBytes,load.Sha);
    }
    internal Entry CaptureNatural(Ticket plan,NaturalNormalWritten save,ReadOnlySpan<byte> normalBytes)
    {
        if(plan==null||plan.Initial||save==null||!save.Success||save.Profile!=Profile||save.Mode!=Mode||save.Generation!=Generation||save.Countdown!=1)
            throw new ArgumentException("exact-history-natural-normal-write");
        return Capture(plan,save.Stamp,normalBytes,save.Sha);
    }
    private Entry Capture(Ticket plan,Stamp stamp,ReadOnlySpan<byte> normalBytes,string independentlyObservedSha)
    {
        if(stopped||pending==null||!ReferenceEquals(plan,pending))
            throw new InvalidOperationException("exact-history-capture-token");
        if(stamp==null||stamp.Board<=0||stamp.Round<0||stamp.Tick<0||stamp.Wave!=20||stamp.Waves!=20||
           stamp.Flags!=2L*(stamp.Round+1L)||normalBytes.Length==0||normalBytes.Length>Maximum||
           (previous!=null&&(stamp.Board!=previous.Board||stamp.Round!=previous.Round+1L||stamp.Tick<=previous.Tick)))
            throw new ArgumentException("exact-history-native-boundary");
        // Only native supplied bytes are copied. A mismatched SHA cannot
        // alter an already verified historical entry.
        byte[] copied=normalBytes.ToArray();string hash=Convert.ToHexString(SHA256.HashData(copied));
        if(!string.Equals(hash,independentlyObservedSha,StringComparison.Ordinal))
            throw new ArgumentException("exact-history-native-sha");
        var e=new Entry(plan,stamp,hash,copied.Length);
        slots[plan.Slot]=new Stored(e,copied);previous=stamp;sequence=plan.Sequence;pending=null;
        return e;
    }

    internal Entry Lookup(int key)
    {
        int slot=SlotFor(key);return slot<0?null:slots[slot]?.Meta;
    }

    // Only a verified native restore caller may copy the exact selected entry.
    // No write here; the future menu/death path must separately verify target
    // identity and current save SHA, perform native replacement, read back,
    // then StopAfterRestore. No arbitrary byte retrieval by script protocol.
    internal byte[] RestoreBytes(Entry expected)
    {
        if(stopped||expected==null)throw new InvalidOperationException("exact-history-restore-state");
        int slot=SlotFor(expected.Ticket.Key);
        Stored stored=slot<0?null:slots[slot];
        if(stored==null||!ReferenceEquals(stored.Meta,expected)||Convert.ToHexString(SHA256.HashData(stored.Bytes))!=expected.Sha)
            throw new ArgumentException("exact-history-stale-restore-entry");
        return (byte[])stored.Bytes.Clone();
    }
    internal void StopAfterRestore(Entry expected,string nativeReadbackSha)
    {
        if(nativeReadbackSha!=expected?.Sha)throw new ArgumentException("exact-history-restore-readback");
        _=RestoreBytes(expected);stopped=true;pending=null;
    }
}
#endif
