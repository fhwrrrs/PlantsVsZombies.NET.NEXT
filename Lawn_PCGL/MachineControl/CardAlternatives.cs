#if PVZ_MACHINE_CONTROL
using System;
using System.Collections.Generic;

namespace Lawn.MachineControl;

// One bounded, ordered native placement decision. An unknown prefix is NOT an
// illegal cell: silently skipping it could both reverse original priority and
// act as an oracle for hidden occupancy. No placement is performed here.
internal static class CardAlternatives
{
    internal const int MaxCandidates=24;
    internal static bool Valid(int[] args,int rows=6)
    {
        if(rows is <1 or >6||args==null||args.Length<3||args.Length>1+2*MaxCandidates||
           args.Length%2!=1||!(args[0] is >=0 and <=87 or >=101 and <=110))return false;
        var seen=new HashSet<(int,int)>();
        for(int i=1;i<args.Length;i+=2)
            if(args[i]<1||args[i]>rows||args[i+1]<1||args[i+1]>9||!seen.Add((args[i],args[i+1])))return false;
        return true;
    }

    internal static (int Row,int Col,string Error) Choose(PlantReject.Table table,int type,int[] args,int rows)
    {
        if(!Valid(args,rows))return (0,0,"outside-board");
        if(table==null||!table.available)return (0,0,"alternative-unavailable");
        foreach(var entry in table.rows)
        {
            if(entry.type!=type)continue;
            if(entry.cells==null||entry.cells.Length!=rows*9)return (0,0,"alternative-unavailable");
            for(int i=1;i<args.Length;i+=2)
            {
                int row=args[i],col=args[i+1];char code=entry.cells[(row-1)*9+col-1];
                if(code=='0')return (row,col,null);
                if(!("123456789ABCD".Contains(code)))return (0,0,"alternative-unavailable");
            }
            return (0,0,"no-legal-alternative");
        }
        return (0,0,"alternative-unavailable");
    }
}
#endif
