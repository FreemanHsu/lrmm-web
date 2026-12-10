# T1485 — completed owner→pet recovery wrapper review

The bounded reviewed wrapper has no remaining reproduced combination blocker after root's predecessor-pin correction. No prepare/execute/attest or root wrapper import was performed. No actual future pins/runtime/lease exists or is represented as checked. Actual fresh/recovery can still legitimately stop on ownerMP, full assets, missing pre66 close observation or auth failures; this review does not relax those gates.

## Confirmed issue and correction

Original prior_reference accepted an empty pins map and checked only the independent audit's status, not its report/raw/archive identity. The extracted original function, using existing880 files and an in-memory altered independent report hash, reproduces this missing binding. Root preserved `var/t1484-before-pins-binding.py` and corrected exactly the two checks: six required original evidence paths must be present and all pinned hashes match; independent report/raw/archive hashes must match the original880 evidence. `pins-probe.json` verifies exact six in-memory pins pass and empty/missing-tar/wrong-pin/wrong-independent-report cases reject. No future pins file was written.

## Explicit recovery versus cleanup

Actual method MRO is CompletedOwned.state→LearningOwned.state→RootOwned.state→OwnedSession.state. RootOwned updates explicit recovery's auth proof/latest_state first. LearningOwned starts automatic cleanup only when `self.recovery is None`, so a valid explicit resync is not reclassified as unsolicited recovery. `probe.py` extracts these actual state methods and real auth_progress: synthetic old900 teardown→901 login→901 online retains the first exact close observation, accepts the expected manager proof, and never sets auto_cleanup/errors. Wrong roles, incomplete close and invalid old retry reject.

On accepted new entry, the explicit snapshot calls AuthBase.npc300_boundary(post_resync), which binds accepted latest_state and adopts; it then immediately anchors before asset comparison. Thus a later asset failure retains proved ownership for cleanup. Missing pre66 observation is rejected before that snapshot adoption; inherited LearningOwned.close still waits on the already-dispatched recovery's accepted proof, adopts solely for cleanup, and issues normal logout. It does not issue a second resync or any old learning action. The old close-state wait/anchor fixes remain intact. Root-owned normal close remains conditional on actual auth proof; no fabricated completion is supplied if auth cannot finish.

## Close observation and time

The first matching HTTP snapshot must show exact origin_close and either old epoch/reconnecting or a later empty world with receive66 count0. Root state/auth validation runs before capture. The probe confirms an already-online new66 snapshot does **not** create a boundary, and later observations do not overwrite the first one.

UTC is derived from actual phase clock_start UTC plus the observed snapshot's bridge_ms−start monotonic_ms; the synthetic1500ms observation maps exactly to UTC+0.5s. This is a conservative observed boundary, not a socket timestamp. The helper checks old snapshot≤old_end, all old tail before that bound, and raw new66≥current_start, with coherent UTC/mono and the single180s phase ceiling. If HTTP polling misses this finite pre66 interval, stopping is contractual; no guessed timestamp fallback is introduced.

## Helper/API composition

Fresh uses the fixed completed880 reference's public receipt and actual old rows. Bridge is followed by observe of the exact fresh using only login/select. Explicit resync saves full dispatch before state and metadata offset; recover receives all old-epoch rows, new-epoch rows, the same observed old_end/current_start and current recovered clock, and exactly three requests. It then internally observes newfresh. The inherited subsequent asset_gate supplies combined old+new rows; this is compatible because prefix validates original order then selects the current epoch.

`asset-interface-probe.py` executes one frozen-helper synthetic900→901 sequence using the existing real fixture: fresh bridge, recover(new rows), then observe(combined rows) all pass without replacing asset gates. This is not a new actual run or proof of futureMP retention. Full old/new original66/67/68, eight pets, history, timers and vital debt rules remain those of frozen T1482/T1475; no blanket MP reset, budget3→0 or effect/persistence exception is added.

## Scope, source and close

Explicit slot0/arlen overrides are set before inherited build. New prewrite bypasses old learning menus/receipt requirements only for its five-path whitelist (login/select/cancel/logout/resync). It caps each path, blocks any write after close/cancel, rejects business, checks active wrapper/lease/full source and exact resync body, and permits only one recovery after zero-POST refresh. RootOwned.guard owns recovery/resync_stages rollback before continue_; entering continue remains conservatively dispatched. Cleanup remains available after lease expiry.

Source list covers the root composition, auth/filter/loading envelopes, metadata, all browser helpers, frozen assets and cross-entry library; gateway/web source_hashes and final original pins are included. Future runtime/lease checks retain source commit/map/runtime/deployment, true-integer budgets/PID, UTC issue/expiry and180s ceiling. Main captures unvalidated fresh/recovered candidates, preserves failure state, closes through the existing ownership chain, writes close status before independent raw/source audit attempts, and finally closes the browser. Lease release remains a root post-run audit step.

## Limits

Tests use synthetic authentication metadata/state and the existing real pure asset helpers. They do not verify a future service, actual pre66 timing availability, full socket/auth execution, expected latest offline state, or future pins/runtime/lease values. Current880 result is already complete and must never be cast again. New completed recovery does not prove internal pet effect or long-term persistence; active-pet vitality debt remains explicit. No public source, original evidence, live interface or credential was changed/read.
