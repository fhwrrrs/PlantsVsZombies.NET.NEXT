using System;

namespace Lawn
{
    // Variant-only values; existing Last Stand and Survival budgets/pickers stay untouched.
    internal static class LastStandPoolEndlessRules
    {
        internal const int BoardFormatTag = 0x3145534C; // "LSE1" in little-endian bytes.
        internal const int WavesPerRound = 10;
        internal const int OpeningSun = 5000;
        internal const int RoundSun = 500;
        internal const int MaxWaveBudget = 48;

        private readonly record struct Entry(ZombieType Type, int Cost, int FirstWave, int Weight,
            int GrowthStart, int Growth, int WeightCap);

        // Mapped by the common zombie IDs; DuckyTube remains a native pool variant,
        // not an independent weighted pick (its reference weight is zero).
        private static readonly Entry[] Roster =
        [
            new(ZombieType.Normal, 1, 1, 4000, 100000, 0, 10000),
            new(ZombieType.TrafficCone, 2, 1, 4000, 100000, 0, 1000000),
            new(ZombieType.Newspaper, 2, 1, 1000, 10000, 0, 10000),
            new(ZombieType.Pail, 4, 21, 1000, 50, 2, 5000),
            new(ZombieType.Polevaulter, 2, 11, 1000, 11, 1, 2000),
            new(ZombieType.Door, 4, 31, 500, 31, 2, 3000),
            new(ZombieType.Snorkel, 3, 41, 500, 41, 2, 2000),
            new(ZombieType.Football, 7, 71, 500, 71, 2, 4000),
            new(ZombieType.DolphinRider, 3, 61, 500, 61, 2, 1500),
            new(ZombieType.JackInTheBox, 3, 91, 500, 91, 2, 2000),
            new(ZombieType.Balloon, 2, 81, 2000, 80, 2, 3000),
            new(ZombieType.Digger, 4, 131, 400, 131, 2, 2000),
            new(ZombieType.Ladder, 4, 111, 500, 111, 2, 3000),
            new(ZombieType.Bungee, 3, 101, 200, 101, 2, 1500),
            new(ZombieType.Catapult, 8, 121, 1500, 120, 2, 3000),
            new(ZombieType.Gargantuar, 15, 141, 200, 141, 1, 5000),
            new(ZombieType.RedeyeGargantuar, 20, 201, 200, 201, 1, 5000)
        ];

        // The reference's extra ID 900 has no verified, supported NEXT counterpart.
        internal static bool IsBannedSeed(SeedType seed) =>
            seed is SeedType.Puffshroom or SeedType.Seashroom or SeedType.Sunflower
                or SeedType.Sunshroom or SeedType.Twinsunflower;

        internal static int NextRound(int round) => round == int.MaxValue ? round : round + 1;
        internal static long AbsoluteWave(int round, int wave) => (long)Math.Max(round, 0) * WavesPerRound + wave + 1;
        internal static int Budget(int round, int wave)
        {
            long points = 4 + (AbsoluteWave(round, wave) - 1) * 27 / 100;
            if (wave == WavesPerRound - 1)
                points = points * 3 / 2;
            return (int)Math.Min(points, MaxWaveBudget);
        }

        internal static void SetPreviewRoster(bool[] allowed, int round)
        {
            long lastWave = AbsoluteWave(round, WavesPerRound - 1);
            foreach (var entry in Roster)
                allowed[(int)entry.Type] = lastWave >= entry.FirstWave;
        }

        private static int Weight(Entry entry, long wave) =>
            (int)Math.Min(entry.WeightCap, entry.Weight + Math.Max(0, wave - entry.GrowthStart) * entry.Growth);

        // Local, stable RNG: computing upcoming waves never consumes the board's ordinary gameplay RNG.
        private static uint Next(ref uint value)
        {
            value ^= value << 13;
            value ^= value >> 17;
            return value ^= value << 5;
        }

        internal static int FillWave(int boardSeed, uint profileId, int round, int wave, Span<ZombieType> output)
        {
            if (output.Length < MaxWaveBudget + 1)
                throw new ArgumentException("A wave needs room for its terminator.", nameof(output));
            long absolute = AbsoluteWave(round, wave);
            uint rng = unchecked((uint)boardSeed ^ profileId * 0x9e3779b9U ^ (uint)absolute * 0x85ebca6bU
                ^ (uint)(absolute >> 32));
            if (rng == 0)
                rng = 0x6d2b79f5U;

            int remaining = Budget(round, wave), count = 0;
            bool flag = wave == WavesPerRound - 1;
            if (flag)
            {
                output[count++] = ZombieType.Flag;
                remaining--; // Reserve space/budget for the native flag zombie.
            }

            while (remaining > 0)
            {
                int sum = 0;
                foreach (var entry in Roster)
                    if (Eligible(entry, absolute, remaining, flag))
                        sum += Weight(entry, absolute);

                // Normal is available at every wave and costs one.
                int roll = (int)(Next(ref rng) % (uint)sum);
                foreach (var entry in Roster)
                {
                    if (!Eligible(entry, absolute, remaining, flag))
                        continue;
                    roll -= Weight(entry, absolute);
                    if (roll >= 0)
                        continue;
                    output[count++] = entry.Type;
                    remaining -= entry.Cost;
                    break;
                }
            }
            output[count] = ZombieType.Invalid;
            return count;
        }

        private static bool Eligible(Entry entry, long wave, int remaining, bool flag) =>
            wave >= entry.FirstWave && entry.Cost <= remaining && (entry.Type != ZombieType.Bungee || flag);
    }
}
