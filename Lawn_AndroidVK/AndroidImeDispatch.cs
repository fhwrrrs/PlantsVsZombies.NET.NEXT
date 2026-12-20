using System;
using System.Collections.Generic;

namespace Sexy;

/// <summary>Combines SDL buffered key and text notifications without losing a
/// key-down/up pair between game ticks or writing text into a stale focus.</summary>
internal sealed class AndroidImeDispatch<TFocus,TKey> where TFocus:class where TKey:struct,Enum
{
    private readonly Func<TKey,bool> _isCommand;
    private readonly Queue<(TFocus Focus,TKey Key,char Text,Kind Event)> _queue = new();
    private readonly HashSet<TKey> _bufferedDown = new();
    private readonly HashSet<TKey> _skipPoll = new();
    private enum Kind { Text, KeyDown, KeyUp }
    internal AndroidImeDispatch(Func<TKey,bool> isCommand){_isCommand=isCommand;}

    internal void Text(TFocus focus,char text)
    {
        if(focus!=null&&!char.IsControl(text)&&!char.IsSurrogate(text))
            _queue.Enqueue((focus,default,text,Kind.Text));
    }
    internal void Down(TFocus focus,TKey key)
    {
        if(focus==null||!_isCommand(key))return;
        _bufferedDown.Add(key); _skipPoll.Add(key);
        _queue.Enqueue((focus,key,default,Kind.KeyDown));
    }
    internal void Up(TFocus focus,TKey key)
    {
        if(!_bufferedDown.Remove(key))return;
        _skipPoll.Add(key);
        if(focus!=null)_queue.Enqueue((focus,key,default,Kind.KeyUp));
    }
    internal bool ShouldPoll(TFocus focus,TKey key) =>
        !_skipPoll.Contains(key) && !_bufferedDown.Contains(key) && (focus==null||!_isCommand(key));

    internal void Drain(Func<TFocus> focus,Action<char> text,Action<TKey> down,Action<TKey> up,Action<TKey> releaseWithoutDispatch=null)
    {
        while(_queue.TryDequeue(out var ev))
        {
            if(!ReferenceEquals(ev.Focus,focus()))
            {
                if(ev.Event==Kind.KeyUp)releaseWithoutDispatch?.Invoke(ev.Key);
                continue;
            }
            if(ev.Event==Kind.Text)text(ev.Text);
            else if(ev.Event==Kind.KeyDown)down(ev.Key);
            else up(ev.Key);
        }
    }
    internal void EndPoll(){_skipPoll.Clear();}
    internal void Reset(){_queue.Clear(); _bufferedDown.Clear(); _skipPoll.Clear();}
}
