# Source-compatible automatic collection (SDK checks)
Run `python3 tests/machine-control/AutoCollectorSDK/check.py` from source checkout.
Thirteen deterministic checks: actual C++17 source compiled into AvZ1 plan; actual C++20
source executed as trusted worker only against a fake transport; default-after-
registration ordering and active early-Stop race; explicit disable never followed by default enable; pause/
resume; mask and interval validation; host teardown disables; unsupported explicit
configuration and out-of-order declarations fail closed. Includes bounded read-only post-plan observation, normal/exception/deadline cleanup, and QA-only definitive terminal refusal collection without retry. Existing AvZ1 host (6 checks) and AvZ2 host (9 checks)
also pass. This is not evidence of actual pickup, which requires independent
resource-backed game QA.
