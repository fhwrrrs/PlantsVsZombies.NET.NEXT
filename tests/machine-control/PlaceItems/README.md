# AvZ2 observable place-item subset

This implementation is a source adapter, not raw AvZ data-array access.
The original API defines `APlaceItemType::CRATER=2`, `LADDER=3` and
`APlaceItem::Row()/Col()` in zero-based board coordinates. Its `Value()`
documents a remaining crater-disappearance count. See the read-only reference
AvZ `inc/avz_types.h`, `inc/avz_pvz_struct.h`, and the FE script's
`Judge::IsExistLadder` and `DoomCD` helper functions.

NEXT's own `GridItemType` uses those same values; `Board.AddALadder`,
`Board.AddACrater`, `GridItem.DrawLadder/DrawCrater` and
`Plant`'s Doom-shroom ordinary explosion path establish their grid placement.
`GameConstants.CRATER_TIME=18000` and `Board.UpdateGridItems` decrement
one per normal Playing update and remove a crater at zero. Accordingly:

- Exposes live visible ladder and crater rows/columns/types only. C++ Row/Col
  are zero-based, JSON and wire are one-based. A visible live crater's Value
  is that real remaining placement-blocking count (1..18000), not an inferred
  duration. Invalid/unavailable values are rejected, and ladder Value throws.
- The two supported enum names are present. Other place-item constants,
  private Index/Rank/ID, arbitrary timers, mutable object pointers, and
  original process-memory-array access are not implemented. In particular,
  this does **not** advertise all twelve original item kinds. Synthetic JSON
  cell/type keys are only table identity checks, not AvZ object identities.
- Fog, storms, inactive/modal scenes, and other obscuration yield an
  explicitly unavailable full item observation, not a deceptive empty result.
  We do not attempt to compute a partial fog visibility mask. Even clear
  cells in a fog scene therefore cannot be queried by this general filter.
- Same-tick caching remains demand-only. A complete table (maximum 108
  possible cells/types; scan budget4096) is supplied on each full or delta
  sample. A duplicate or over-budget table is independently unavailable,
  without making an otherwise complete legacy plant/zombie frame incomplete.
- A new Worker requests the optional capability on its native child;
  legacy hosts/binaries still use READY 1 and the old FRAME/END format.
  New-capability children negotiate READY 2 and optionally receive bounded
  ITEMS/I records. Older saved recordings remain readable; a query against
  a recording with no item records fails closed. New recordings validate
  the exact counts/ranges and reject hidden tables before replay.
- No game mutation, object IDs, extra polling, hidden counters from other
  item kinds, or control operations were added. When disabled, no frame
  scan occurs.

## Reproduce

```sh
dotnet run -c Release --project tests/machine-control/PlaceItems
python tests/machine-control/PlaceItems/check.py
```

State-only test doubles exercise the real frame projector's policy, dimensions,
visibility, value and cache; they are not a substitute for a real visible
gameplay trace. The independent C++20 test exercises the actual wire reader,
host and replay validations. The public FE methods `Judge::IsExistLadder` and
both `DoomCD` overloads were also compile-only verified without source changes,
using exact temporary extracts from the already-reviewed files:

- `global.h` SHA256 03a56794c506beb8f8497e70ffc0d9fdf98d525177f8bcdc0a4092c58b1d12fd
- `avz_more.h` SHA256 8ae7cb5b72f437cde4c37ddcd4fa7f445d712f77b1abe01d858c8c48dff8e29e

Those third-party sources and generated binaries are not copied into NEXT.
No claim is made that the complete FE script runs or that the same support
extends to arbitrary terrain items. GL Release build 0 errors
(assembly SHA256 ab14590c4e772ebc0693d7d49c2909af3638fd4a9ac3d4660f2dc58e05dbea21).
