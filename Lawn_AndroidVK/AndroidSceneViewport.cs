using System;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace Sexy;

// The single 800x480 projection shared by board/UI render paths and touch.
// Pixels in Board are in swapchain coordinates, not Android view pixels.
internal readonly struct AndroidSceneViewport
{
    internal const int Width = 800, Height = 480;
    internal readonly Rectangle Board;
    internal readonly Point BackBuffer;
    internal bool CanDraw => Board.Width > 0 && Board.Height > 0;
    internal float Scale => Board.Width / (float)Width;
    internal AndroidSceneViewport(Rectangle requested, int width, int height)
    {
        BackBuffer = new Point(width, height);
        Board = Rectangle.Intersect(requested, new Rectangle(0, 0, width, height));
    }

    // SpriteBatch's orthographic projection derives from Viewport.Width/Height.
    // The GPU viewport already adds X/Y; adding another translation is incorrect.
    internal Matrix SpriteScale => Matrix.CreateScale(Scale, Scale, 1);
    internal static Matrix PrimitiveProjection(int w, int h) =>
        Matrix.CreateOrthographicOffCenter(0, w, h, 0, 0, 1);

    internal void Bind(GraphicsDevice device)
    {
        if (!CanDraw) return;
        device.Viewport = new Viewport(Board);
        device.ScissorRectangle = Board;
    }

    internal Rectangle Clip(Rectangle logical)
    {
        if (!CanDraw) return Rectangle.Empty;
        logical = Rectangle.Intersect(logical, new Rectangle(0, 0, Width, Height));
        if (logical.IsEmpty) return Rectangle.Empty;
        int x = Board.X + (int)Math.Round(logical.X * Scale);
        int y = Board.Y + (int)Math.Round(logical.Y * Scale);
        int r = Board.X + (int)Math.Round(logical.Right * Scale);
        int b = Board.Y + (int)Math.Round(logical.Bottom * Scale);
        return Rectangle.Intersect(Board, new Rectangle(x, y, r - x, b - y));
    }

    internal Vector2 Touch(Point clientPixel, Point logicalWindow, out bool inside)
    {
        inside = false;
        if (!CanDraw || logicalWindow.X <= 0 || logicalWindow.Y <= 0) return new Vector2(-1, -1);
        float x = (clientPixel.X + .5f) * BackBuffer.X / logicalWindow.X - Board.X;
        float y = (clientPixel.Y + .5f) * BackBuffer.Y / logicalWindow.Y - Board.Y;
        inside = x >= 0 && y >= 0 && x < Board.Width && y < Board.Height;
        return new Vector2(x / Scale, y / Scale);
    }
}
