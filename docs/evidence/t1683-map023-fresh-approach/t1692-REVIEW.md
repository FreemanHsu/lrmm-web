# T1692 — actual933 pure approach and conditional summon geometry

No public/source/Git changes, browser, HTTP or game actions. Original failed933 and normal934 close are untouched. These are pure calculations using actual snapshots and exact archived execution sources; they are **not reconstructed DOM observations**.

## Inputs and exact algorithms

`extract.py` reads actual T1683 `fresh_entry` and `root_failed_current`. It verifies and extracts only five source members from the original execution tar: test_fireball_live.py, fireball_growth_once.py, navigation.js, world-player.js, owner_pet_session.py. Each member SHA must equal the original report's source map. `sources.json` binds report/raw/archive and those source bytes.

`geometry.cjs` uses the original Navigation flags, metadata, planMove, approach_visible_monster JS plus its exact INTERIOR_PARTY, and original candidate_for('023'). Actual owner raw C=T=(164,151) is used as the local-position condition; actual DOM readiness, actor animation/local position, selection and synchronization are unknown. No new navigation algorithm is introduced.

For the pet geometry only, the condition is: a future successful normal summon supplies a valid owner_stationary_report seed at the same point, a consistent current actor generation and normal single selection of active0. The numeric generation1 in this isolated model is explicitly hypothetical and proves no real lifecycle. No actual pet record/8F/BC or receipt is invented. The production `_owner_pet_seed` supports that coordinate rule only when its full stationary/peaceful conditions hold.

## Original algorithm result

Both actual snapshot input sets return `null` from the original approach JS.

Fresh933:

- 4:160/resource197/HP64 C=(179,128), entry generation1: all81 nearby ±4 goal cells have A* paths, lengths27..35 points. None reaches the original total-goal<=17 gate, so no planMove/native test is reached.
- 4:179/resource197/HP55 C=(173,150), T=(180,147), generation4:38 nearby goals blocked;43 valid A* paths require31..38 points. Again none reaches the<=17 gate.

At `root_failed_current`,4:160 has left the actual entity set.4:179 retains the same geometric result. Instrumented candidate counts return exactly the same result as untouched approach JS; all traces are retained.

## Immediate summon at the same point is not established as useful

Original candidate_for('023') returns **no candidate** even under the favorable hypothetical stationary summon/selection conditions:

- To4:160 C, channel0 and channel1 native paths both succeed but have29 points, exceeding the unchanged25-point attack-candidate bound.
- To4:179 C, both channels stall after3 points; to its current T, both stall after5 points.
- These paths have no foreign metadata. Switching from owner to pet channel alone does not remove this obstruction.

Thus this evidence does not support skipping approach and summoning immediately as a reliable shortcut. It also does not prove what the original live DOM contained; the offline failure is independently reproducible from actual authoritative data.

## Requested <=33 total-goal conditional calculation

Only the original `r.path.length<=17` total-goal predicate was replaced with<=33 in memory. Original per-command maxSteps8/maxNativeSteps9 and INTERIOR_PARTY local<=17/reported<=49, metadata, actor identity and original path rules remain unchanged.

| Actual input | Conditional navigation hint | Original total A* points | First normal planned target | First local/reported native |
|---|---|---:|---|---|
| fresh933 | (178,132), near current4:160 |27| (166,143) |ok9 /ok9|
| failed-current933 | (176,146), near current4:179 |31| (166,143) |ok9 /ok9|

This demonstrates the total-goal17 cap can exclude a target whose **first** ordinary segment is valid under all existing per-segment gates. It is a possible bounded four-segment approach input, not proof that four live segments will succeed: this task did not execute or assume later75, collision updates, unchanged targets, final proximity or an attack. No guard is changed in the repository. Root can evaluate a narrow explicit four-segment total-goal option while retaining fresh rechecks and no-resend rules; no larger search or new route driver is required by this finding.

`geometry01.log` keeps the first original calculation, `geometry02.log` adds exact approach rejection tracing, and `geometry03.log` adds only the requested33-point conditional variant. Reproduce with `node var/t1692/geometry.cjs`; extracted sources/inputs are local and frozen. `result.json` holds full paths and candidate traces; `manifest.json` hashes the bounded evidence. There is no live acceptance, target reservation, arrival or persistence claim.
