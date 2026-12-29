#if PVZ_MACHINE_CONTROL
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;

namespace Lawn.MachineControl;

// Game-thread-only. No engine references: tests drive the identical command path.
internal sealed class Protocol
{
    public const int MaxAhead = 3000, MaxPending = 64;
    private record Order(long Id, int Tick, Input Action);
    private readonly List<Order> orders = new();
#if PVZ_AVZ_PRIVATE_COMPAT
    internal bool PrivateHasPending => orders.Count!=0;
#endif
    private readonly Dictionary<long, object> results = new();
    private readonly Queue<long> resultOrder = new();
    private long serial, epoch;
    internal long Epoch => epoch;
    private object board;
    private bool wasActive;
    private int tick;
    internal readonly record struct Input(string Verb, int A, int B);
    private static bool Int(string s, out int v) =>
        int.TryParse(s, NumberStyles.None, CultureInfo.InvariantCulture, out v);
    internal static object Error(string message) => new { ok = false, error = message };

    public void Step(object currentBoard, bool active, int currentTick, Func<Input,string> apply)
    {
        if (!ReferenceEquals(currentBoard, board) || wasActive != active || currentTick < tick)
        {
            foreach (var o in orders) Finish(o, "cancelled-state-changed", currentTick);
            orders.Clear();
            epoch++;
        }
        board = currentBoard;
        wasActive = active;
        tick = currentTick;
        // Stable submission order for simultaneous actions; never silently execute a missed tick.
        for (int i = 0; i < orders.Count;)
        {
            Order o = orders[i];
            if (o.Tick > tick) { i++; continue; }
            orders.RemoveAt(i);
            Finish(o, !active || o.Tick != tick ? "missed-tick" : apply(o.Action), tick);
        }
    }

    public void Disconnect() => orders.Clear();

    private void Finish(Order o, string result, int observedTick)
    {
        results[o.Id] = new { ok = true, id = o.Id, result, requestedTick = o.Tick, observedTick };
        resultOrder.Enqueue(o.Id);
        while (resultOrder.Count > 256) results.Remove(resultOrder.Dequeue());
    }

    public object Request(string line, Func<int,object> snapshot)
    {
        string[] a = line.Split(' ', StringSplitOptions.RemoveEmptyEntries);
        if (a.Length == 0) return Error("empty");
        if (a[0] == "state" && a.Length <= 2)
        {
            int page = 0;
            if (a.Length == 2 && (!Int(a[1], out page) || page > 65535)) return Error("bad-page");
            return new { ok = true, protocol = 1, epoch, tick, active = wasActive, state = snapshot(page) };
        }
        if (a[0] == "result" && a.Length == 2 && long.TryParse(a[1], NumberStyles.None,
                CultureInfo.InvariantCulture, out long id))
        {
            if (results.TryGetValue(id, out object done)) return done;
            return orders.Any(o => o.Id == id) ? new { ok = true, id, result = "pending" } : Error("unknown-id");
        }
        if (a[0] != "at" || a.Length < 4 || !long.TryParse(a[1], NumberStyles.None,
                CultureInfo.InvariantCulture, out long e) || !Int(a[2], out int when)) return Error("bad-command");
        if (!wasActive || board == null) return Error("inactive");
        if (e != epoch) return Error("stale-epoch");
        if (when <= tick || (long)when - tick > MaxAhead) return Error("tick-out-of-range");
        if (orders.Count >= MaxPending) return Error("queue-full");
        int x = 0, y = 0;
        bool valid = a[3] switch {
            "seed" => a.Length == 5 && Int(a[4], out x) && x is >= 1 and <= 10,
            "cell" => a.Length == 6 && Int(a[4], out x) && Int(a[5], out y) &&
                      x is >= 1 and <= 6 && y is >= 1 and <= 9,
            "collect" => a.Length == 5 && Int(a[4], out x),
            "shovel" => a.Length == 4,
            _ => false
        };
        if (!valid) return Error("invalid-input");
        var order = new Order(++serial, when, new Input(a[3], x, y));
        orders.Add(order);
        return new { ok = true, id = order.Id, epoch, tick = when, result = "queued" };
    }
}
#endif
