# T1033 root one-shot review

Prepared only; **not executed**. No HTTP/network/SQL/account/browser/service control was performed. Only these two files were written in `/private/tmp/t1033-subset/`; no repository or old worktree files were changed. Root may copy `one-shot.py` into `var/` without changing its bytes, inspect it, then pin the copied SHA. There is no import-time execution; `--help` exits before helpers, files or network are read.

## Fixed sequence and limits

One normal owned login and character select: slot2 `1707120702`, complete living023 entry, no active pets and all six original pocket rows. The only selectable target is ordinary208 pocket1, level20/XP73469/HP182/MP58, summoned once to active0. Owner level20/XP67300/GP8004676/HP73/MP15 and scroll8115 pocket2×7 remain exact. All six pets, including protected278 pocket5 aliveHP610/MP49 and the other four, retain their full decoded assets and source evidence.

Normal keyboard `5` must resolve to subset `[0,1]`. A visible `保存到组 5` button saves that selection through the production UI; a hard refresh must preserve its local preference, default current selection to all, and send zero POST. Normal keyboard5 is pressed again. This tests the accessible save action, **not** a browser Ctrl+5 interception claim. No direct preference or selection writes are used.

The script enumerates only 12 local goals around the current owner. Each participant must move to its exact T1027 target under `maxSteps:4,maxNativeSteps:4`; local and authoritative-reported native paths must each be at most4 steps, remain023 interior, and stay beyond6 cells from current living monster cell/target observations. Both participants need nonzero local movement and a target different from their reported C, avoiding same-cell/no-ACK ambiguity. It rechecks the selected candidate in the intercepted POST guard before dispatch. No safe candidate means **zero movement**; it still performs the already-authorized one recall/resync/logout to restore the six-pocket layout. No alternative route, follow-up move or retry is attempted.

At most one `/api/move-members` sends owner73 and pet74, one each. Normal `worldPreview.commandSelected` provides the production request, and the guard compares its exact body. The returned non-atomic receipt must list written slots `[0,1]`. Original RX75/76 are separately checked for unique slot/target, current generation/request-id and raw C; normal UI local completion is a separate observation. A moving76 may legitimately have `position_valid:false` when C differs from T: the script does not turn local completion into wire stationary authority. Owner validity and absence of resync flags remain checked. Unselected current motion rows must be byte-for-field equal; this fixed fresh fixture has only owner+pet0 motions, so that exclusion set is normally empty.

One normal recall must resolve original53→8E→new67 into first empty pocket1, with the existing pure `PetRecall` proof. One owned resync must produce fresh original66/67, full six-pocket assets, and the exact saved owner target cell. Then one exact normal logout must close only this owned epoch/retry/roles context. It does not assert a general active-pet cross-entry save fix. `save_claim` remains false pending independent root review; `save_scope` identifies the actually checked recovered six-pocket assets and owner cell.

Every business write has the exact current full asset, count and ownership guard. First error, changed identity/vitals, unknown/partial send, missing raw proof, deadline, or changed source stops further business actions. Failure cleanup attempts **only normal owned logout**, once; it does not auto-recall, resync, heal, fight, consume or repair after an unknown operation. A failed summon/move/recall may therefore leave the selected pet active; the report preserves that for root review. An unowned/new epoch is never adopted for cleanup. A sent but unverified logout is not retried.

Allowed POST paths are exactly login/select/summon/move-members/recall/resync/logout, each at most once; final order is checked, with move-members omitted only for no-safe-candidate. Expected outbound zone counts are initial64/69, then one8D, optional one73+one74, one8C. After owned resync only64/69 may appear. This proves zero72/98/7A/other business writes through source-pinned dispatch plus counters; the normal capture is RX-only and does not pretend to contain raw TX73/74 bytes.

## Existing code reused

- `PositiveOwnedSession`, `positive_once`, `positive_resync`, `preparation_lifecycle`, `preparation_frames`, full-asset helpers, bounded waits and sanitized RX capture conventions from `test_pet_target_live.py` and `live_owned_session.py`.
- T1021 recall-only exact epoch/retry/previous-close pattern, including exact post-logout epoch+1 and roles verification. The script's narrow `close` marks ownership released only after that proof; it does not rely on the inherited premature close flag.
- `PetSummon(rid,1,0,life)` and `PetRecall(rid,0,life)` with full actual replay, not synthetic67, guessed arrivals or new codecs. The T1021 lifecycle helper's fixed pocket5 was changed only to the assigned pocket1.
- Growth driver's complete pet projection and `q.cross_entry_pets`: all six packet120B sources remain exact across entries except the established original96..99 time bytes; every functional field including budget/vitals remains checked. Within an epoch non-target full rows are exact. Target transfer exceptions are limited to raw-proved placement, budget and equipment durations; all14 stats, XP and identity stay exact.
- Existing `INTERIOR_PARTY` plus the stricter four-step and current-monster rejection checks.

The old growth `scope` is intentionally not called because it hardcodes protected278 as dead. Current exact baseline retains278 alive/49MP. Historical effect18:5 is not blindly preserved: one current original66 and applicable original45 expiry supply current effects/budget. Only disappearance of18:5 is allowed in the copied comparison; no new effect start or masked vital/stat change is accepted. All original snapshots remain unchanged in the report.

## Root input schema

The script deliberately does not inspect or control processes. `--gateway-pid` and the runtime PID are root attestations, cross-bound to the lease. No PID, epoch or previous-close is hardcoded. The newly loaded runtime707 with `last_close:null` is compatible, once root fresh-checks and augments it.

Keep the existing `var/t1032-loaded-runtime.json` format: `source_sha256` is **gateway/*.py plus gateway/cipher-table.json** (currently200 entries), `assets` remains the271 `{bytes,sha256}` cache mapping, and `http_sha256` retains paths without a leading slash. Critical HTTP pins must include `index.html`, `world-player.js`, `live-connection.js`, `navigation.js`, `member-selection-ui.js`. `manifest_sha256` may be retained as existing root provenance; the script checks each actual asset's hash/bytes rather than interpreting that opaque manifest digest.

Add only:

- `driver_source_sha256`: `d.source_hashes(EXTRA)` from this script's imported existing helper and exact `EXTRA` tuple. This includes full gateway/web product sources and reused browser helpers; it is **not** compared with the backend-only loading dictionary.
- `offline_state`: the full root-fresh offline state. At execution the script GETs current state and requires the same mode, epoch, retry, phase, connected/ready, world/pending and transport.
- Refresh `attested_at_utc` after the root's actual fresh verification; the preflight accepts at most120 seconds. Preserve `source_commit` and `gateway_pid` with their true loaded/source provenance.

Lease JSON must include the following exact bindings (root supplies values):

```json
{
  "owner": "root",
  "status": "active",
  "character": "1707120702",
  "slot": 2,
  "purpose": "T1033 one subset move",
  "max_move_members": 1,
  "gateway_pid": "actual integer PID",
  "source_commit": "same as runtime",
  "runtime_sha256": "hash of augmented runtime file",
  "baseline_sha256": "d0195da9ea6df30fd128f609682464497f7f500aa71e4b95b59eeb20c7fa13fb",
  "proof_sha256": "hash of root-review.json",
  "script_sha256": "hash of unchanged copied one-shot.py",
  "before_offline_epoch": "actual integer epoch",
  "before_owned_close": "exact transport.last_close object or null",
  "expires_at_utc": "timezone-aware ISO8601"
}
```

The script reads and pins this lease; it does **not** create, mutate, release or take over a lease. Root owns that lifecycle and should release only after reviewing final state. `source_commit`/`gateway_pid` are trusted root attestations, not independent OS process inspection.

The baseline is fixed to `docs/evidence/t1021-pet18-actual02/report.json.gz`, SHA above, unique `final_assets` epoch705, with that directory's existing `root-review.json`. Its original root proof status, report/source binding, full asset/raw67 and normal-close assertions are checked. All four input-file hashes are explicit arguments.

Review-only invocation shape (not executed):

```text
python3 -B var/<root-copied-script>.py --execute --gateway-pid <root-attested-pid>
  --baseline docs/evidence/t1021-pet18-actual02/report.json.gz --baseline-sha256 <exact>
  --proof docs/evidence/t1021-pet18-actual02/root-review.json --proof-sha256 <exact>
  --lease <fresh-root-lease> --lease-sha256 <exact>
  --runtime <augmented-fresh-runtime> --runtime-sha256 <exact>
  --output <new-exclusive-output-directory>
```

## Offline validation actually performed

- Pure Python compile and `--help`; module import performs no helper import or file/network action.
- Existing archived actual705: exact scope, full six-pet cross-entry comparison, fresh66 effect/budget, and original lifecycle-prefix replay passed.
- Pure existing summon payload is `8d 01 00`; pure subset example is `73 be 7e` plus `74 00 bd 7e`, never72. Empty/single/reversed/duplicate subsets reject.
- Altered ownerMP, selected208MP, protected278MP and other-petHP are rejected by the full asset checks.
- Exact-owned epoch/retry mutations reject. Pure mocked close tests prove only the correct final epoch/roles marks ownership released; wrong epoch and duplicate logout fail without success flags or replay.
- Node executes only production pure navigation and the candidate expression against synthetic in-memory grids: bounded safe candidates, blocked/near-monster zero candidates, normal pending rejection, our own intercepted reservation recheck and wrong selection rejection passed. No network or browser was used.
- One initial offline probe stopped at a missing `tests/unit` import path; rerun with the explicit existing test path passed. No production defect or live action was involved.

No claim of actual subset movement, browser shortcut acceptance, live lifecycle acceptance or saved state is made by this preparation. Root must inspect the concrete script, freeze final inputs and review any subsequent run independently. No further temporary-driver expansion is planned.
