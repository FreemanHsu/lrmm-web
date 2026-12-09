# T1031 · Ordered subset move plans

Assigned baseline `5524fa30`, isolated branch `codex/t1031-subset-plans`.
This delivery changes only the pure Python subset planner, the navigation
export, their two focused tests, and this note. It implements the T1027
partial-group target rule on top of the T987 selected-member model. The
T989 death, ambiguous-current-position and final-write protections remain
caller responsibilities; they are not inferred from a pure plan.

## Python contract

`build_subset_move_plan(records, motions, actors)` accepts a strict list of
2..4 exact `{slot, generation, target}` dictionaries, in strictly increasing
slot order. It reuses `owner_move_plan._participants` for the complete current
effective roster and `build_selected_move_plan` for every actor's exact fields,
strict integers, generation and u8 target list. Empty, single, duplicate,
unsorted, unknown, stale or variant-1 selected members are rejected. Invalid
unselected active records also fail the full-roster check. Variant 1 remains
excluded from the effective roster under the unchanged existing contract.
HP, status, passability and authorization are not decided here.

The frozen `SubsetMovePlan` retains a tuple of frozen selected plans and a
`payloads` tuple of immutable bytes. These are separate existing owner `73 x y`
or pet `74 activeSlot x y` bodies in actor order. Even when the selected list
covers the entire roster, it does not become 72. `public()` returns fresh
`{'actors': [...]}` dictionaries and coordinate lists. `matches(records,
motions)` rechecks the entire effective roster and all selected identities;
changing an unselected effective participant invalidates the plan too. Mutable
inputs and private record tails are not retained.

Root's integration contract is the independent `/api/move-members` endpoint
with `{epoch, actors: [{slot, generation, target}]}`. This subtask does not add
that endpoint or any sender. The caller owns request locking, readiness,
epoch/entry/connection, HP/status, collision, pending and ambiguous-position
checks, plus a synchronous final guard before each real payload write. A tuple
of bodies is not an atomic server operation. Partial writes, uncertain sends
and real 75/76 responses must be handled by the caller without fabricated
arrival, retry or owner-motion authority.

## Navigation contract

`N.planSubsetMove(nav, actors, goal, options={})` takes 2..4 current simulation
actors with strictly increasing unique `serverSlot` values 0..3 and safe
integer generations (pets require a positive generation and variant 0).
The caller resolves selection against the current authoritative roster; this
pure helper cannot compare a supplied generation to absent live state.
Coordinates are integer u8 cells and must be valid on each member's channel.
Malformed counts, ordering, identities, positions and options fail closed.

The first selected participant targets the exact click. Each later pet at
movement slot `s` has `activeSlot=s-1` and targets
`[goal.x + activeSlot - 1, goal.y + (activeSlot & 1)]`. Slots are never compacted,
including pet-only and sparse selections. An owner, if present, is first.
For example, slots `[0, 3]` target `[x,y]` and `[x+1,y]`; `[1,2,3]` target
`[x,y]`, `[x,y+1]`, `[x+1,y]`. This is not the old 72 owner-history formation.

Every member reuses `planActorMove` with its own actual motion reference and
owner channel 0 or pet channel 1. An in-flight edge uses the existing
`motionReference` endpoint convention. `route`, `maxSteps` and
`maxNativeSteps` pass through unchanged per member, with no multiplication by
the group size. Options accept native/A* and nonnegative safe integer limits
or Infinity. Existing all/single defaults and behavior are unchanged.

The existing `planActorMove` may return `ok` with `shortened:true`: `maxSteps`
limits its candidate route index, `maxNativeSteps` limits the chosen final
native path, and a native route may stall before the click. Root explicitly
accepted strict formation preservation for this batch. If any member's target
is shortened or changed, the entire subset returns `formation-blocked` with
empty `actors`, `targets`, `path` and `paths`. A blocked or out-of-bounds member
also rejects the entire plan. There is no clamping, formation translation,
member omission or enlarged budget. A distant click under a finite budget may
therefore fail; the normal UI should ask for a nearer reachable target. This
does not make nearby subset movement unavailable or change old single/all
short-segment behavior.

Successful output includes `status:'ok'`, `subset:true`, ordered `actors` and
`targets`, `path` for the first participant, and `paths` for all participants in
the same order. `requested` and `target` are the exact primary goal,
`shortened:false`, with primary `remaining` and `routeStatus`. This preserves
the ordinary command marker and progress-tracking shape. It neither mutates
actors nor queues updates, predicts arrival or sends requests.

## Offline checks and limits

Passed:

- `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit:gateway python3 -B -m unittest -v test_subset_move_plan test_selected_move_plan test_owner_move_plan`: 44 tests, including 7 new subset methods with occupancy/subset and malformed-input vectors.
- `node tests/js/test_subset_move_plan.js`: all 11 legal multi-member subsets, sparse/pet-only/all-four targets, real per-member starts and channels, bounds, invalid identities/options, in-flight reference, native/A* per-member budgets, shortening/stall rejection, purity and unchanged old planner outputs.
- `node tests/js/test_party_navigation.js`.
- `node tests/js/test_selected_member_movement.js`.
- `node tests/js/test_owner_move_transport.js`.
- `node tests/js/test_move_ui_notification.js`.
- `git diff --check`.

`node tests/js/test_navigation.js` could not load its required generated
`web/world.json` in the isolated worktree (ENOENT before assertions). No
replacement fixture, shared cache copy or world-data generation was used.
Root can run that existing suite in its data-equipped integration checkout.
No network, server, SQL, browser, service/process control or shared-cache
operation was performed. These checks do not establish real-server or
normal-page subset acceptance; public endpoint, pending/partial-send guards,
normal UI integration and actual acceptance remain root's work.
