# AvZ2 241030 value utilities: AGrid comparison/hash and ARangeIn

Independent source-compatible ordinary value helpers; no new game requests,
engine object writes, injected code, hidden observations or raw addresses.

Reference is official AvZ2 2.8.2 release commit
[`b964abcc83fffcaa55334a3253abb6781b02772f`](https://github.com/vector-wlc/AsmVsZombies/commit/b964abcc83fffcaa55334a3253abb6781b02772f):

- [`inc/avz_types.h` 69–86](https://github.com/vector-wlc/AsmVsZombies/blob/b964abcc83fffcaa55334a3253abb6781b02772f/inc/avz_types.h#L69-L86): `AGrid` comprises `int row,col`, memberwise equality and lexicographic three-way comparison, and provides a hash specialization. File SHA256 `05cc3a45f3e0e5412d8a9d1641397cce75b0243e0971f52050ec20840024ec55`. NEXT implements value-only comparison and field-wise integer hashing rather than reusing the old object representation's raw-byte hash; there is no promise of identical numeric hash values, original ABI or all of `AGrid`/`APosition` conversion/formatting functionality.
- [`inc/avz_global.h` 43–46](https://github.com/vector-wlc/AsmVsZombies/blob/b964abcc83fffcaa55334a3253abb6781b02772f/inc/avz_global.h#L43-L46) declares `bool ARangeIn(int num,const std::vector<int>& lst)`, SHA256 `8fb581b2c34799f88f141508284613cc7cf0835be45f02c6b0f8fac66f80c75a`.
- [`src/avz_global.cpp` 6–11](https://github.com/vector-wlc/AsmVsZombies/blob/b964abcc83fffcaa55334a3253abb6781b02772f/src/avz_global.cpp#L6-L11) checks whether the given integer is an actual member of the list (not an inclusive numeric interval), SHA256 `cbceb834101e17ab7abd752dd5ef6f1295993319bac5c7a84736e99359e0de2e`.

## Reproduce and evidence

```
python3 tests/machine-control/AvZ2ValueUtils/check.py /path/to/pinned/FE/source
```

FE reference is the actual user-supplied repository pinned at
`11217f6d6be5396e361edb6ac92584f47ee06297`; checker validates source file digests
using existing AvZ2Audit. The script compiles/runs only the newly written ordinary
C++20 `values.cpp`, separately performs external source syntax-only checking,
and never links or executes the original external utility or plugins. GCC
strict `-std=c++20 -pedantic-errors -Wall -Wextra -Werror` passed:

- Static comparator/signature tests, negative/extreme signed coordinates,
  row-major sort, unordered-set duplicate elimination, unordered-map key lookup
  and hash consistency; vector and braced enum/int membership, absent/interior
  values, duplicate entries, negative/empty lists and extremal integers.
- Full unmodified FE `util.h` byte-for-byte SHA256
  `851e8778c249a22546c23ac1752f5d34a68ad20dfbf745522c24b3887573c879`
  passed syntax-only, explicitly instantiating `RemoveDuplicates<AGrid/int>`,
  `MergeVectors<AGrid/int>` and checking `HasIntersection`. This is source
  compile evidence, not runtime behavior. In particular FE's own
  `RemoveDuplicates` takes its vector by value, not reference; no silent fix for
  that original semantic issue was attempted.
- Exact full original FE `avz_more.h:211–226` GridHitCD SHA256
  `f5a629f253f898b06643a11728b6a4f6661908e0ad4822e876da8dec1e76ad71` remains
  BLOCKED: concrete compiler errors `AZombie::State`, `JudgeHit`,
  `AnimationPtr`, `SlowCountdown`, `FreezeCountdown`. No missing ARangeIn error.
  These dependencies are not invented, nor inferred to be visible by ordinary
  control. Full original FE remains uncompiled/unexecuted.
- The existing independent ATickRunner actual C++20 wire regression also passed.

Combined in-progress SDK header tested SHA256
`56ac99337fb0c729eaa745e3d99a3ee647522966f56bc2b8709c6c0c0929ac9f`, including
then-current independent place-item additions. No new game executable built for
this pure value change.
