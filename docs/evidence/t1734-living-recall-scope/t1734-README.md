# T1734 — bounded existing recall-only recovery candidate

Candidate only; no public source, Git, authentication, service, network or game action was changed or run. The original T1730 failed report remains failed. This does not repair the server's level-up behavior or prove that the next entry will preserve its values.

## Installation surface

Root may replace exactly the three corresponding `tests/browser/` files with these candidate files after review. Each has an original `.before` copy and a unified `.patch`; exact before/candidate hashes are in `candidate-sha256.json`. No fourth module, new mode, authentication path, CLI, checkpoint factory or transport was added.

- `fireball_growth_once.py`: only `fresh_scope` changes. Existing `run_growth_once`, UI preparation/late full-state observation, preview, single recall, polling and failure behavior are AST-identical.
- `fireball_growth_assets.py`: only constructor scope and the explicit `recall_only` branch of `check` change.
- `fireball_growth_motion_ledger.py`: only prepared recall constructor scope and explicit rejection of `from_checkpoint` after recall-only change. Actual register, raw motion, seed, generation and receipt composition remain unchanged.

The repeated private `_recall_source` predicate requires an ordinary resource208 active0, true integer level20..21, fourteen true u16 stats, full current-stat evidence, HP aliases equal and `0 < HP <= maxHP`, and `0 <= MP <= maxMP`. Only `prepared_active=True, map_id='023', recall_only=True` may use it. Owner remains level20/SP3/fullHP. Defaults, normal prepared003 and wounded023 growth retain their previous policy. Level20..21 is this recovery scope, not a claim about general game eligibility.

## Complete protection retained

The new scope permits the already observed low initial HP/MP; it does not authorize later damage. The recall-only branch now replaces the battle half-health stop with explicit no-progression/no-damage checks, while retaining `_health`, raw/SSE replay, full six-pet lifecycle, owner and inventory/timer/skills/quests/44/economy comparisons, precise writes and MotionLedger:

- No post-initial B6/B8/46 or owner BC; no owned positive 7B/7C damage or owned 6E death, including histories whose final values recover.
- Active0 BD permits only monotone bounded current HP/MP. The existing exact same-all14stats/synergy BC exception is still bound to a confirmed current recall's real interval and raw proof, before the unique53. Unbound, changed, duplicate, reordered or out-of-window BC remains rejected.
- Owner remains full and alive, with existing first-damage and monotone BD checks. Unknown RX, other asset changes and mixed writes still stop.
- Only one registered recall is possible. Summon/attack stages and registration remain rejected; neither asset nor motion checkpoint can continue a recall-only ledger as a growth cycle.

The root's private fresh-entry bridge must independently prove the exact saved full120B source and all assets before initial acceptance. This candidate does not replace that bridge or mask HP/MP/projection revisions.

## Evidence and finite checks

`check03.log`: 9 test groups passed. Run with `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python var/t1734/check.py`.

1. Actual948 latest full candidate is read unchanged: ordinary208 level21, XP82869, statsHP75/196 and MP17/60. Old scope rejects; candidate scope accepts. This is scope evidence only, not a future entry or recall claim.
2. Two synthetic full entry/operation chains reuse the existing T1635/T1708 producer: observed948 selected-pet fields are encoded in a synthetic raw67; production PetLifecycle and OwnerPetSession seed reconstruct all six pets/current motion. Other full-entry assets come from that existing synthetic fixture. Real GrowthAssets, MotionLedger, PetRecall, raw53/8E/67, matching SSE, actual-shaped HTTP reply registration and the unchanged flow are exercised. One stays75/17; one has real-model BD77/19 during UI preparation and freezes the refreshed source. Both make exactly one synthetic recall and no attack/summon. This is not the T1735 actual reentry bridge; the future server packet is not invented as evidence.
3. A BD arriving after source freeze still rejects at prewrite; there is no retry. HP/MP decrease followed by restoration, owner damage history, XP, unbound BC, unknown packet, mixed command and unrelated asset changes reject. Scope rejects malformed integer/level/vital/mode combinations.
4. Actual942 original raw plus existing strict entry bridge, same-entry BD and real recall receipt replay completely. Candidate results equal the original current-helper results for every proof. Original report remains failed; no reclassification of its execution status.
5. Actual default T1641 and T1647 full proof outputs remain identical. AST comparison records all unchanged functions in `unchanged-default-functions.json`.
6. Seven actual942 BC gate counterexamples run against the new exact branch: no proof, duplicate, changed stat/synergy, before/after interval and after53.
7. Root caught a draft battle-address mistake: active storage key `0:0` was incorrectly used instead of battle key `0:<owner entity_id>`. `gateway/gameplay.py:46` and the existing original6E reducer establish the latter. The pre-fix draft is preserved. The exact old branch misses three synthetic valid encoded 7B/7C/6E owned events; the fixed branch rejects all three. A full-module synthetic incoming pet hit followed by same-value HP restoration is also rejected before final acceptance. `battle-identity-correction.json` records this limitation and correction; the draft was not installed.

## Failures and limits

`check01.log` preserves the first test-only Python conditional-spacing syntax error. `check02.log` contains the seven initially passing groups; it predates root's battle identity finding and cannot be treated as coverage for that issue. `fireball_growth_assets.pre-battle-id-fix.py` preserves that wrong candidate. `check03.log` is the corrected result. No previous actual file was edited.

New UI/HTTP actions are test doubles; reducers, full raw/SSE/state guards and motion/receipt registration are real functions. There is no live recall, no new authentication/cleanup validation, no claim of persisted current75/17, no server level-up repair and no closure of global vital/persistence debts. Root retains actual entry, authorization, dispatch, normal cleanup and later independent audit responsibility.

`source-sha256.json` pins the explicitly used source/evidence files, not an asserted complete execution-source archive. `manifest.json` maps all local deliverables and byte hashes. Candidates are frozen; further work requires root review.
