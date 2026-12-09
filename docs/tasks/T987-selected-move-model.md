# T987 selected member move model

Pure model delivery on actual baseline `7aa7556f`, branch
`codex/t987-selected-move-plan`. The task note names an earlier baseline;
this delivery follows the assigned worktree's actual HEAD.

`build_selected_move_plan(records, motions, actor)` accepts exactly one actor
with `slot`, `generation`, and `target`. Slot 0 encodes the owner's independent
three-byte body `73 x y`; slots 1..3 encode the corresponding real active pet
slot as four bytes `74 (slot - 1) x y`. Coordinates are a strict two-element
list of integer u8 values; bools, integer subclasses, extra/missing actor fields,
multiple actors, empty slots, and stale generations are rejected. Duplicate
actor lists are rejected; duplicate JSON object keys cannot be recovered after
decoding into a dict and remain the transport parser's responsibility.

The model reuses `owner_move_plan._participants` unchanged for full strict
roster validation. Variant 0 is selectable; variant 1 is excluded; unknown or
malformed active variants fail even when selecting another member. HP, MP,
effects, positions, and pocket contents do not infer participation. Sparse
active slots keep their original wire slot number.

The frozen plan retains only immutable effective-roster `(slot, generation)`
pairs, one immutable selected actor, and payload bytes. `public()` allocates a
fresh single-row `actors` list and target list on every call. No input records,
private tails, credentials, or input container references are retained.
`matches(records, motions)` validates the complete current roster again and
requires both its exact identity/generation tuple and the selected identity to
match. Replacing any effective participant invalidates an old plan, including
when an unselected participant changes. Consistently replacing an excluded
variant-1 pet does not change the effective roster, matching the existing 72
model's contract; malformed or inconsistent excluded records still fail.

This helper grants no send authority. Its caller must perform readiness,
connection/epoch/world/zone, eligibility and passability checks, pending handling,
and final synchronous validation under the shared write lock. It neither polls
nor predicts arrival, synthesizes 75/76 responses, batches multiple members, nor
changes the existing 72 codec or owner plan. Positions equal to the target do
not prove success. Server behavior, API wiring, UI, configuration, and live
acceptance remain outside this subtask.

Validation uses synthetic offline unit vectors only: exact 73/74 bodies for all
eight occupancy sets, sparse/disabled/unknown slots, full-roster identity and
generation changes, invalid shapes/types/bounds, immutable independent output,
and the existing 72 regression suite. Test output is local to this worktree's
exclusive `var/t987-selected-move-model` directory; bytecode caches are disabled.

Validation result: 37 tests passed (18 selected-member tests and 19 existing
owner-plan tests), using:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit:gateway python3 -m unittest -v test_selected_move_plan test_owner_move_plan
```

Log: `var/t987-selected-move-model/unit-tests.log`. No live server, network,
configuration, SQL, browser, or shared cache access was used.
