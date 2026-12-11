# T1696 — actual935 two-origin pet geometry

Pure local calculation only. Original935 failed execution remains unchanged: three normal moves, zero summon/attack, normal936 close. No future entry/entity is asserted, no public/root file was changed, and no browser/network/game action occurred.

The actual final935 snapshot has owner reported C=(170,139), T=(177,140). Its current197 entities are4:167/gen4/HP55 at C=T=(169,148), and4:173/gen7/HP63 at C=(184,157),T=(184,150). Exact archived navigation.js and candidate_for('023') sources were SHA-checked against the execution report. Input flags/metadata/entities are original and immutable.

## Two explicitly conditional models

We evaluate the real pet candidate predicate after assuming a consistent new actor generation and normal single selection. Those assumptions are not actual summon or DOM evidence. Paths are channel1, local and reported starts to BOTH current entity cell and target, <=25 points, metadata<100 and distance<=24.

| Condition |4:167 paths (local/reported to cell, then target)|4:173 paths|Predicate result|
|---|---|---|---|
| a: local completed owner T177,140; reported summon seed C170,139 |ok13 /stalled2 /ok13 /stalled2|ok18 /ok25 /ok11 /ok18|4:173 only|
| b: future raw66 **if actually proves**177,140, with both starts there |ok13 /ok13 /ok13 /ok13|ok18 /ok18 /ok11 /ok11|both,4:167 first by distance|

All successful paths have no foreign gate metadata. The same candidate sets are obtained from T1678 OWNER_CANDIDATE with only its native channel switched0→1. An additional0..1023 target-id bound, matching the actual pet predicate, does not change these actual entity results. Original channel0 happens to yield the same sets here; no general equivalence of channels is claimed.

**Condition a is geometry only:** production `_owner_pet_seed` reports the owner's raw C, and C!=T means `owner_projection` with position_valid false, not `owner_stationary_report`. This calculation does not bypass the existing lifecycle/motion guard or demonstrate that same-entry summon/attack would be authorized. The assumed pet local position at owner-completed T is not an observed DOM position. Condition b is likewise not evidence of future saved position or future monster availability.

## Minimal root connection

`owner-pet-channel1-hint.txt` is a read-only planning hint derived from T1678 OWNER_CANDIDATE. It retains current ready/map/no-pet/idle/no-pending/generation checks, the actual owner local point plus reported point, original metadata and <=25-point paths; uses channel1 and the actual attack id range. It creates no target binding, request or authorization. Root should record each real state/geometry as planning_only, require the hint epoch to equal that state, and compare each entity field-for-field against current_target for that same state before using it as a stop condition. This creates no simulated pet and leaves actual sim/motion untouched.

For a real future full023 entry, root can read this hint **before** calling approach_visible_monster. Nonempty means the planning condition does not require further owner approach, so preserve the real complete observation/navigation boundary and proceed only through the existing normal summon/selection path. If approach is needed, the same hint can be a `stop_when` predicate in the existing `test_fireball_live.walk`, evaluated after full current asset checks; this permits stopping after a sufficient normal segment instead of pursuing an obsolete navigation goal. Keep the four-move budget and every arm/dispatch geometry and asset guard unchanged.

After the real summon, always rerun the original `candidate_for('023')` using actual current pet generation/local/reported motion and current entities; only its result plus complete lifecycle/assets and normal prewrite guard can authorize an attack. Never carry4:167/4:173, their generations, positions or HP into a new entry as a chosen target. A hint cannot manufacture stationary seeding, UI synchronization, server arrival or life persistence. This task proposes no resync/relogin or additional action to force those conditions.

## Files and bounded reproduction

`extract.py` reads only report and selected execution members; `sources.json` fixes their hashes. `geometry.cjs` runs the original candidate and both hints under Node with the two labeled conditions, retaining unchanged actual input. `result.json` gives complete paths/status/metadata; `geometry01.log` is the initial two-condition result and `geometry02.log` also checks the exact id-bounded hint. Both completed without error. Reproduce with `node var/t1696/geometry.cjs`. No source or actual record was edited. `manifest.json` freezes the bounded artifacts.
