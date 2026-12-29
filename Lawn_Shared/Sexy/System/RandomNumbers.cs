using System;
#if PVZ_REPLAY_QA
using System.Collections.Generic;
[assembly:System.Runtime.CompilerServices.InternalsVisibleTo("MaintenanceSmoke")]
#endif

namespace Sexy
{
    public/*internal*/ static class RandomNumbers
    {
        public/*internal*/ static int NextNumber()
        {
            if (RandomNumbers.r == null)
            {
                RandomNumbers.Seed();
            }
            #if PVZ_REPLAY_QA
            if (qa != null) return (int)qa.Invoke(r, 0, 0);
#endif
            return RandomNumbers.r.Next();
        }

        public/*internal*/ static int NextNumber(int ceiling)
        {
            if (RandomNumbers.r == null)
            {
                RandomNumbers.Seed();
            }
            #if PVZ_REPLAY_QA
            if (qa != null) return (int)qa.Invoke(r, 1, ceiling);
#endif
            return RandomNumbers.r.Next(ceiling);
        }

        public/*internal*/ static float NextNumber(float ceiling)
        {
            if (RandomNumbers.r == null)
            {
                RandomNumbers.Seed();
            }
            #if PVZ_REPLAY_QA
            if (qa != null) return BitConverter.Int32BitsToSingle((int)qa.Invoke(r, 2, BitConverter.SingleToInt32Bits(ceiling)));
#endif
            return (float)RandomNumbers.r.NextDouble() * ceiling;
        }

        public/*internal*/ static void Seed()
        {
            #if PVZ_REPLAY_QA
            if (qa != null) { Seed(qa.NextSeed()); return; }
#endif
            RandomNumbers.r = new Random();
        }

        public/*internal*/ static void Seed(int seed)
        {
            #if PVZ_REPLAY_QA
            if (qa != null) qa.ResetJournal(seed);
#endif
            RandomNumbers.r = new Random(seed);
        }

#if PVZ_REPLAY_QA
        // Present only in explicit disposable QA builds. Uses the actual
        // System.Random seeded implementation, recording method and result.
        // No reflection or access to runtime-private implementation state.
        internal sealed record QaCall(int Method, int Argument, long Result, QaCall Previous);
        internal sealed record QaCheckpoint(int Seed, int Reseeds, int Calls, QaCall Tail);
        private sealed class QaJournal
        {
            readonly int initial;
            Random seeder;
            int seed, reseeds, calls;
            QaCall tail;
            internal QaJournal(int initial) { this.initial=initial; seeder=new Random(initial); }
            internal int NextSeed() { checked { reseeds++; } return seeder.Next(); }
            internal void ResetJournal(int value) { seed=value; calls=0; tail=null; }
            static long Draw(Random rng,int method,int arg)=>method switch
            {
                0=>rng.Next(),
                1=>rng.Next(arg),
                2=>BitConverter.SingleToInt32Bits((float)rng.NextDouble()*BitConverter.Int32BitsToSingle(arg)),
                _=>throw new InvalidOperationException("Unknown random call")
            };
            internal long Invoke(Random rng,int method,int arg)
            {
                if(calls>=1_000_000)throw new InvalidOperationException("QA RNG journal limit");
                long result=Draw(rng,method,arg);
                tail=new QaCall(method,arg,result,tail);calls++;
                return result;
            }
            internal QaCheckpoint Capture()=>new(seed,reseeds,calls,tail);
            internal Random Restore(QaCheckpoint c)
            {
                if(c.Calls<0||c.Calls>1_000_000||c.Reseeds<0||c.Reseeds>1_000_000)
                    throw new InvalidOperationException("Invalid QA RNG snapshot");
                var history=new Stack<QaCall>(c.Calls);
                for(var n=c.Tail;n!=null;n=n.Previous)
                {
                    if(history.Count>=c.Calls)throw new InvalidOperationException("Bad QA RNG history");
                    history.Push(n);
                }
                if(history.Count!=c.Calls)throw new InvalidOperationException("Bad QA RNG length");
                var restored=new Random(c.Seed);
                foreach(var n in history)
                    if(Draw(restored,n.Method,n.Argument)!=n.Result)
                        throw new InvalidOperationException("QA RNG replay mismatch");
                seeder=new Random(initial);
                for(int i=0;i<c.Reseeds;i++)seeder.Next();
                seed=c.Seed;reseeds=c.Reseeds;calls=c.Calls;tail=c.Tail;
                return restored;
            }
        }
        private static QaJournal qa,qaVisual;
        private static Random visualRng;
        internal static class QaParticles
        {
            internal static int NextNumber()=>qaVisual==null?RandomNumbers.NextNumber():(int)qaVisual.Invoke(visualRng,0,0);
            internal static int NextNumber(int ceiling)=>qaVisual==null?RandomNumbers.NextNumber(ceiling):(int)qaVisual.Invoke(visualRng,1,ceiling);
            internal static float NextNumber(float ceiling)=>qaVisual==null?RandomNumbers.NextNumber(ceiling):
                BitConverter.Int32BitsToSingle((int)qaVisual.Invoke(visualRng,2,BitConverter.SingleToInt32Bits(ceiling)));
        }
        internal static void QaBegin(int seed,bool separateParticles=false)
        {
            if(qa!=null)throw new InvalidOperationException("QA RNG already active");
            qa=new QaJournal(seed);
            Seed();
            if(separateParticles)
            {
                qaVisual=new QaJournal(seed^0x12542365);
                int visualSeed=qaVisual.NextSeed();
                qaVisual.ResetJournal(visualSeed);
                visualRng=new Random(visualSeed);
            }
        }
        internal static QaCheckpoint QaCaptureVisual()=>qaVisual?.Capture();
        internal static void QaRestoreVisual(QaCheckpoint snapshot)
        {
            if(snapshot!=null)
                visualRng=(qaVisual??throw new InvalidOperationException("QA visual RNG inactive")).Restore(snapshot);
        }
        internal static QaCheckpoint QaCapture()=>qa?.Capture()??throw new InvalidOperationException("QA RNG inactive");
        internal static void QaRestore(QaCheckpoint snapshot)
        {
            r=(qa??throw new InvalidOperationException("QA RNG inactive")).Restore(snapshot);
        }
#endif
        private static Random r;
    }
}
