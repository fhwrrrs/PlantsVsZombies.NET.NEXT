#if PVZ_MACHINE_CONTROL
using System;
using Sexy;

namespace Lawn.MachineControl;

internal static class OrdinaryGridVisibility
{
    // DrawFog uses positive-x image cells with a scaled upper-left position.
    // If any nonzero alpha tile might cover a column, decline the WHOLE cell
    // (including a cob's adjacent cell), even when part of it is still visible.
    // No enemy, hidden plant location or per-cell fog alpha is disclosed.
    internal static bool[] CaptureColumns(LawnApp app,Board b)
    {
        int cols=Constants.GRIDSIZEX;
        bool[] clear=new bool[cols];
        if(app==null||b==null||app.IsStormyNightLevel()||app.mGameMode==GameMode.ChallengeInvisighoul)return clear;
        if(!b.StageHasFog()){Array.Fill(clear,true);return clear;}
        if(!float.IsFinite(b.mFogOffset)||!float.IsFinite(Constants.S)||Constants.S<=0||
            b.mGridCelFog==null||b.mGridCelFog.GetLength(0)!=cols||b.mGridCelFog.GetLength(1)!=7)return clear;
        double left=double.PositiveInfinity;
        for(int col=0;col<cols;col++)
            for(int y=0;y<7;y++)
                if(b.mGridCelFog[col,y]!=0)
                    left=Math.Min(left,Math.Floor((col*80.0+b.mFogOffset-15+Constants.BOARD_EXTRA_ROOM)*Constants.S));
        for(int col=0;col<cols;col++)
        {
            // GridToPixelX is independent of row in a regular fog board.
            double right=Math.Ceiling((b.GridToPixelX(col,0)+Constants.New.Board_GridCellSizeX)*Constants.S);
            clear[col]=right<left;
        }
        return clear;
    }

    internal static bool EntireCellVisible(bool[] columns,int row,int col,int rows)
        =>columns!=null&&row>=0&&row<rows&&col>=0&&col<columns.Length&&columns[col];
}
#endif
