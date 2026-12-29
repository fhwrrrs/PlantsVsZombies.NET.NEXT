#ifndef AVZ_NEXT_FE_GRID_H
#define AVZ_NEXT_FE_GRID_H

// Opt-in source migration for the ordinary visible subset of crescendo's
// grid cooldown helpers. No original addresses or raw countdown arrays.
// Do not include alongside the original memory-bound definitions.
#include <avz.h>
#include <limits>

namespace cresc {
inline constexpr int GridCooldownUnavailable = (std::numeric_limits<int>::max)();

inline bool GridCooldownKnown(int row, int col) {
    return AvZNext::PublicGridCooldown(row, col).has_value();
}
inline bool GridCooldownKnown(AGrid cell) {
    return GridCooldownKnown(cell.row, cell.col);
}

inline int DoomCD(int row, int col) {
    const auto value = AvZNext::PublicGridCooldown(row, col);
    return value ? value->crater : GridCooldownUnavailable;
}
inline int DoomCD(AGrid cell) { return DoomCD(cell.row, cell.col); }

inline int IceTrailCD(int row, int col) {
    const auto value = AvZNext::PublicGridCooldown(row, col);
    return value ? value->ice : GridCooldownUnavailable;
}
inline int IceTrailCD(AGrid cell) { return IceTrailCD(cell.row, cell.col); }

// Original row-only API reads an entire raw row timer, even outside the
// playable board. A real positive visible cell proves that timer. A row
// without such evidence is unavailable, never a guessed zero.
inline int IceTrailCD(int row) {
    int proven = GridCooldownUnavailable;
    for (int col = 1; col <= 9; ++col) {
        const auto v = AvZNext::PublicGridCooldown(row, col);
        if (!v || v->ice == 0) continue;
        if (proven != GridCooldownUnavailable && proven != v->ice)
            return GridCooldownUnavailable;
        proven = v->ice;
    }
    return proven;
}

inline int GridCD(int row, int col) {
    const auto value = AvZNext::PublicGridCooldown(row, col);
    return value ? value->Remaining() : GridCooldownUnavailable;
}
inline int GridCD(AGrid cell) { return GridCD(cell.row, cell.col); }
}

#endif
