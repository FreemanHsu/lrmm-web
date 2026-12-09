# T1033 authentication patch review

Prepared only; no product file was edited and no network/browser/account/service operation was run. Deliverable: `/private/tmp/t1033-auth-patch.py`. It is a review-only exact-source transformer: `patch_source(text)` returns patched text; `--self-test`, `--check` and `--diff` are offline. It has no apply/execute-live command.

Frozen input `var/t1033_subset_live.py` SHA256:
`9208e628ab27ffb8675924e51e1af6af08d46e012f1bc596d8fdd6447c61e08d`

Resulting patched source SHA256:
`2308a6d4beb4e3229ab90b0686ebad72c27a1d74bef3939085997635c2b76cc1`

## Narrow behavior change

The run records the existing `var/standalone-events.ndjson` byte offset before authentication. Its reader uses only this run's tail, bounded to2MiB, then cuts at the frozen current snapshot's event ID/time. Raw journal dictionaries, login tokens, manager ticket contents, roster/name data and other arbitrary fields are not written into the new proof. Only approved phase/login-status/protocol metadata and the public selection epoch/selection_id/status are retained.

A business `/api/characters/select` accepts either initial manager1 success, or **one** original manager0 → `LoginRejected` → observed complete login+manager close → immediately next epoch/retry+1 manager1 → selecting chain. Every attempt must have the exact allowed authentication protocol counts/order, no zone, no handoff, no world/motion/pending, and one original waiting selection. Exactly one successful `/api/login` is the only previously dispatched POST. Current protocol counts must match the original tail. Source-pinned backend behavior plus original events establishes progression; `transport.last_close` supplies the explicit complete-close observation, not an invented journal close event.

The auth proof runs before inherited `expect_response` starts, so the former deterministic guard rejection fails immediately rather than waiting for a nonexistent selection response. The route guard verifies again immediately before forwarding. This removes the observed failure without changing normal business intents, `PATHS`, counts, asset checks, selection UI, movement, summon/recall, resync or normal online logout.

If cleanup finds an owned **selecting** session, it uses only normal `/api/characters/cancel` with the exact current `epoch + selection_id`. It latches the attempt before dispatch, rechecks the full pure-auth chain, and verifies normal close to epoch+1, same retry, no world/pending/zone and complete login+manager roles. Cancellation may run after the business lease expires, just as owned logout may. It has its own inherited bounded40-second close observation. A sent/attempted cancel is never retried.

Cleanup alone may accept one additional `TimeoutError` authentication hop, never for character selection. It is bounded to3 total attempts, at most one manager0 rejection and one timeout. Each earlier close must be observed either in current `last_close` or in a boundary already accepted by this same session object. Thus a third epoch without the earlier locally saved close proof is rejected; a timeout cannot authorize business continuation. This is optional exception cleanup, not general epoch adoption.

Uncovered conditions deliberately stop for root: >1 rejection, >1 timeout, >3 attempts, journal truncation/overflow/missing evidence, unknown events/protocol, incomplete close, unknown world/current generation, any zone/handoff, a previously dispatched select/business POST, or failure while still connecting instead of selecting. No unrelated session is cancelled. A route-time race after the preflight can still abort the inherited response wait; the patch does not introduce a new general HTTP event framework.

## Checks actually performed

`python3 -B /private/tmp/t1033-auth-patch.py --self-test --check` passed:

- Initial success; once-proved manager0 retry accepted.
- Missing rejection evidence, old epoch, world/online state, zone traffic, incomplete close and extra business dispatch rejected.
- Timeout cannot authorize select; bounded cancel-only timeout accepted.
- Third-attempt cleanup requires previously retained close proof; duplicate rejections rejected.
- Exact input SHA/patch anchors and patched Python compilation passed.

An additional offline read-only probe replayed actual02's original metadata from event230 through its frozen `login_roster` snapshot284. It proved original711 manager0/LoginRejected, current complete close711, and712/retry2 manager1/selecting with no zone. Only allowlisted fields were retained. This does not treat the now-stale712 snapshot as current live authority.

A pure mocked patched-class close probe passed: selecting emitted only `/api/characters/cancel` with712 plus its exact selection_id; matching final offline713 released ownership and set exact-close verification; a repeated cancel was rejected. No real POST or browser was involved. Root independently checked the transformer/self-tests too.

## Root application

Import the patch module with bytecode disabled; call `patch_source` on the unchanged9208 text and inspect/compare the returned text before writing it. The helper refuses changed input rather than guessing anchors. After application, re-pin the resulting script SHA in the next lease and retain runtime/source/driver hashes as required by the existing script. The business success path still has the original exact final `PATHS` sequence; cancel is only exception cleanup and does not turn an authentication failure into successful business completion.

No further implementation or live action is pending in this subtask.
