#if PVZ_MACHINE_CONTROL
using System;
using System.Collections.Generic;

namespace Lawn.MachineControl;

// Only ordinary cells confirmed visible by the caller. Native ice coverage
// and the actual crater lifetime are read, not reconstructed from legacy x86
// pointers, guessed pixel offsets or any hidden future movement.
internal static class GridCooldownProjection
{
    internal sealed record Cell(int row,int col,int ice,int crater);
    internal sealed record Table(string columns,Cell[] cells);

    internal static Table Capture(Board b,int rows,bool[] columns)
    {
        if(b==null||rows is <1 or >6||columns==null||columns.Length!=9||
            b.mIceTimer==null||b.mIceTimer.Length<rows||b.mGridItems==null)
            return new Table("000000000",Array.Empty<Cell>());
        var mask=string.Concat(Array.ConvertAll(columns,v=>v?'1':'0'));
        if(!mask.Contains('1'))return new Table(mask,Array.Empty<Cell>());
        int[,] crater=new int[rows,9];
        bool[,] invalid=new bool[rows,9],seen=new bool[rows,9];
        int scanned=0;
        foreach(var item in b.mGridItems)
        {
            if(++scanned>4096)return new Table("000000000",Array.Empty<Cell>());
            if(item==null||item.mDead||item.mGridItemType!=GridItemType.Crater)continue;
            int r=item.mGridY,c=item.mGridX;
            if(r<0||r>=rows||c<0||c>=9||!columns[c])continue;
            // Duplicate, nonpositive and out-of-range native values are not
            // silently treated as an empty/unblocked tile.
            if(seen[r,c]||item.mGridItemCounter is <=0 or >18000)invalid[r,c]=true;
            seen[r,c]=true;crater[r,c]=item.mGridItemCounter;
        }
        var result=new List<Cell>(rows*9);
        for(int r=0;r<rows;r++)
        {
            if(b.mIceTimer[r]<0)continue;
            for(int c=0;c<9;c++)
            {
                if(!columns[c]||invalid[r,c])continue;
                bool covered=b.IsIceAt(c,r);
                // Native ordinary Zamboni/Bobsled trails are at most 3000
                // ticks; permanent/unsupported special-mode ice is unknown.
                int ice=covered?b.mIceTimer[r]:0;
                if(covered&&(ice<1||ice>3000))continue;
                result.Add(new Cell(r+1,c+1,ice,crater[r,c]));
            }
        }
        return new Table(mask,result.ToArray());
    }
}
#endif
