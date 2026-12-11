# T1742 — disabled single8/5SP allocation guard candidate

Pure local candidate only. No actual allocation, learning, cast, login, browser, service or SQL occurred. Current task prerequisite remains ownerLv20/SP3, so this candidate rejects it. No in-progress T1740 report was read as evidence. Future owner22/SP>=5, current saved assets and a fresh full023 entry must be independently proved by root first.

## Ownership / candidate

Only `var/t1742` was written. `skill8_allocation_assets.py` is a proposed new `tests/browser/skill8_allocation_assets.py`; `skill8_allocation_assets.patch` is the add-file patch. No public code, existing var or Git was changed. `ROOT_REVIEWED=False` and constructor `enabled=False` make it disabled. Enabling is a future root review/integration choice; no CLI, HTTP sender, authentication, recovery or fireball executor is included.

Scope is exactly slot2 name1707120702/type0, map023, owner level22 with >=5 current SP, six full original pocket pets, learned skill8 row0/0, exact current allocation profile8. This map/level scope is the experiment's prerequisite, not a new game allocation rule. Other skills1/2/3/4/7 remain byte-for-field unchanged. SP may exceed5; precisely5 is spent. Learned8 is never learned again.

## Minimal interfaces

- `SkillEightAllocationAssets(fresh, rows, *, enabled=False)`: reconstructs complete raw entry and current assets; disabled unless both review flag and explicit enable are true. Fresh source must be a new authenticated entry, zero business writes. Future previous-run→fresh/save continuity stays with root's separately reviewed bridge.
- `observe(state, rows, *, requests=(), skill_events=())`: same-entry complete observation. Returns `full_assets_verified`, `allocation_confirmed`, current receipt and entry evidence. One observed46 or47 is legal pending, never confirmed. `skill_events` must contain the cumulative **current dispatch→snapshot** safe `skills_state`/`skill_allocation_operation` events, current epoch and ordered IDs/times. Pass original full request history consistently; defaults exist for pure callers, not permission to omit actual root evidence.
- `cancelled(state, rows, *, requests=())`: records a fully proved zero-allocation/zero-write boundary before any arm. Root must perform and independently record the actual normal preview/cancel and supply its complete unchanged request list; this pure method cannot attest which DOM button was used.
- `intent(state)`: returns exact epoch/skill8/points5/expected{0,0,currentSP}, without a generated request ID.
- `prewrite(state, body, rows, *, dispatch=False, requests=())`: call once for normal arm, then once with `dispatch=True` at actual write guard. Body includes the actual normal UI request_id. Both check full current state; dispatch retains its own actual complete before. No retry, second arm, second dispatch or new request after an attempted dispatch.
- `result(state, rows, *, requests, skill_events)`: only call for the completed result, after normal polling. Requires confirmed exact current model receipt + full raw dual proof + matching final SSE + exactly one matching HTTP200. Returns detached `{before,after,body,proof,raw,fireball_capability}`. An unknown/refusal/conflict, missing evidence, timeout-finalization or mismatched source poisons this guard and preserves `failed_candidate`; further business is rejected. Root cleanup remains independent.

All snapshots/raw/receipts remain original. Normalization is confined to comparison copies after each changed skill/SP/player value has been reconstructed from original packets. RX floor uses the exact already-proved logical raw prefix, not a guessed gateway sequence or coarse timestamp cutoff.

## Existing normal I sequence to reuse

Use the already authenticated normal OwnedSession and existing source/lease/cleanup gates; do not invoke the old whole single7 self-cast runner.

1. Root separately validates future22/SP>=5 and fresh bridge, then initializes this guard. Keep complete candidate snapshots before validation and supply original raw prefix.
2. Focus `#skills-toggle`, press `i`, require visible `#skills-panel`. Select `#skill-allocation-select` value `'8'`, fill `#skill-allocation-points` with `'5'`. Existing input automatically previews; there is no extra preview button. Compare UI choice/preview with the model:1/5,spent5,remaining currentSP−5.
3. Record request count/full history, click `#skill-allocation-cancel`, require zero additional POST and zero48; call `cancelled` on the real post-cancel snapshot.
4. Select8/fill5 again. **After UI preparation**, read the real complete state and `observe`; freeze `intent`. Root's normal arm/dispatch hook calls `prewrite` twice with the same actual UUID/body; only dispatch freezes the actual wire-time asset before. Confirm via existing `x.click('#skill-allocation-confirm','/api/skills/allocate',expected,fresh=True)`. No direct48.
5. Poll current snapshots/receipt with bounded existing wait. Supply the original raw/SSE prefix. Pending partial47/46 is only pending. Failures are not retried. OwnedSession's request record is allowed to acquire its actual `http_status` once; its body/path/other fields cannot change.
6. `result` requires the complete dual evidence. Wait normal UI allocation busy=false and confirmed current request before considering any later action. Current skills_state/normal capability must equal fireball level1 `{skill:8,level:1,target:'monster',mp_cost:15,max_distance:8,cooldown_ms:5500}`. No fireball is sent by this guard. Normal root close is outside it; no resync/recovery included.

Browser stream generation and actual preview focus/click are still enforced by existing SkillAllocationUI/OwnedSession and root integration. The pure guard binds server epoch/entry_generation/retry, full owner motion generation, source and real request. It does not invent a browser stream field.

## Reused protection and finite bounds

`counter_learning_assets` supplies strict complete66/6×120B67/68/43/44/4A/46, PetView/raw identity, true integer current stats and natural owner BD. `slot2_exit_assets.entry` adds the existing original current remote visibility/78 classification. `single7_assets._protect` and `_owner_bc_repeat` retain full pet fields, inventory/equipment including duration, owner nonvitals/budget/cell/XP/GP, skills, quests,44 and synthesis protection. Any ownerBC here must exactly repeat all14 already replayed stats/free_points/budget; no new B8/B6/49, move, combat, cast or economic action is allowed. No timer decrement is silently normalized: same-entry original68 inventory/timer rows stay exact. A legitimate newly observed timer mutation currently stops and requires review, as in the reused guard.

`SkillAllocationIntent` and `allocation_result` are the production pure model/decoder. Original47 row trailing four undefined bytes are retained in raw evidence and decoded only by that implementation; nonzero tails are tested. All six skills and current points must match each emitted skills_state.47-first can expose level1 capability while operation is still pending; this does not authorize a cast.

Time bound is180 seconds from fresh. Only initial normal auth command counts plus one48 and the already bounded empty heartbeat are allowed. No reentry, source replacement, reset, refund, second allocation or hidden cleanup action is authorized by this class.

## Checks / failures / evidence boundary

`check03.log`: eight finite groups passed in3.390 seconds. Reproduce with:

`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python var/t1742/check.py`

- Disabled/default and current20/SP3 rejection; future22/SP5 or7 is explicitly **synthetic**.
- Both46→47 and47→46; nonzero47 undefined tail; exact SP debit5 and level1/allocated5; single receipt remains pending; actual-shaped production model receipt and skills_state/capability projection.
- Preview/cancel unexpected POST, wrong body/true integer types, repeated arm/dispatch, wrong skill, missing/duplicate/stale raw, prior/unknown receipt, prefix changes and failed HTTP stop.
- Inventory/timer, six raw pets, old skill, GP, owner budget,44, epoch/entry/latest changes, new49 and extra cast write reject.
- Natural owner BD accepted; damage followed by restoration still rejects. Full request record may acquire only its HTTP status, not change body.
- Wrong/missing/out-of-order skillstate, wrong capability/epoch and HTTP/body mismatch reject.

The new fixture starts from the historical872 six-pocket entry used by the existing single7 tests, modifies a **synthetic** original66 map/level and original46 SP consistently, and uses production capture/decoder/Intent for new packets. It does not claim future level22 stats, future pet records, save/recovery, normal browser behavior or an actual successful skill8 allocation. Root's eventual real full entry may contain different genuine stats/pets/inventory; this guard binds their complete original bytes rather than prescribing historical values.

`check01.log` preserves six first failures: a draft demanded raw bytes for every RX count, but historical capture contains65/CE counts without bodies. `skill8_allocation_assets.draft01.py` is retained. The corrected contract keeps those two initial counters fixed (<=1, no new repeats), does not synthesize their payloads or claim an authentication replay; all captured asset RX remains counted exactly. `check02.log` has seven passes; `draft02.py` predates the final small request-status completion/full operation SSE comparison hardening. `check03` is the final eight-group check.

`source-sha256.json` records exact relevant source/evidence bytes at delivery, including all T1731 files. It is a selected dependency manifest, not a full runtime source archive. Root must still freeze the eventual complete execution closure, actual fresh ancestry and normal UI observations. Candidate is now frozen; no actual allocation is authorized or claimed.
