# T1476 — bounded T1473 driver review

No additional unsafe-write or root-close blocker was found in the reviewed candidate. This does **not** approve live execution: the independent full asset guard and historical866→fresh bridge remain T1475/root prerequisites. No public source was changed; no browser, network, SQL, VM, service or live entry was run.

## Time / RX boundary

`var/t1473/owner_pet_positive_mode.py:109` takes rows with `received_ms > before.bridge_ms`, after checking the captured prefix. The real-model synthetic fixture passes at `before + 1` and `before + 0.125`; an MP row with the **exact same float timestamp** as `before.bridge_ms` is excluded and the proof rejects with `Actual owner MP and success99 both required`. See `probe.json` and `probe01.log`. Input objects remain unchanged.

This is a fail-closed boundary ambiguity, not an observed live failure. `gateway/bridge.py:10` uses `time.monotonic_ns()/1e6`; rows within the same integer millisecond ordinarily retain distinct fractional values. The probe does not demonstrate that a post-snapshot wire event can receive an identical timestamp on the actual host. Do not replace `>` with `>=`: that could replay a row already incorporated into the before snapshot. If exact ties must be supported, the smallest defensible correction is an explicitly checked before/after `zone:receive:153/188/189` counter boundary over the original ordered captured rows, with missing/count mismatches rejected. Both driver and T1475 independent proof must use the same boundary; do not introduce a guessed time epsilon or call local replay ordinals actual RX sequence. No such behavior patch is included without that requirement.

## Preview / dispatch interval

The actual UI freezes the complete pet row, target generation/entry, owner MP and positions. `previewValid()` and `confirm()` (`web/owner-pet-positive-ui.js:69,103`) recheck them. The real component, loaded with the existing test harness prefix, was narrowly exercised for owner MP growth, target pet MP growth and generation replacement: each removes the preview, disables confirmation, and sends zero POST (`ui-probe.json`). The driver may consequently wait to its bounded timeout rather than silently refreshing/reselecting. This is conservative behavior, not authority to retry. A clearer future diagnostic could stop immediately when the preview disappears; it must not automatically re-preview or resend.

Between driver snapshot and HTTP dispatch, a changed UI MP produces a different body or invalid preview; the existing request guard checks the exact expected body, and the production session performs its own final state validation. Natural owner MP increase **after** the frozen request is already supported by the real model replay: it advances MP baseline before the unique60 debit. Target/retry/entry drift is rejected; no recovery or target substitution is performed by this mode.

## Failure preservation / cleanup / one shot

The candidate saves `owner_pet_positive_before_cast` and saves `owner_pet_positive_result_candidate` before receipt or asset validation. The one-shot latch is set before DOM work, there is exactly one guarded cast call, and no login, resync, reload, logout or CLI path is added. It never waits for a pet45 effect or labels success99 as effect/persistence evidence.

If the click/response wait fails before dispatch, `OwnedSession.write` can leave an armed request. This is **not** a root-close blocker: the actual `var/t1060_root_runner.py:454` close path resets `self.armed=None` before reading current state. A pure AST-prefix probe confirms the reset with a simulated pending cast arm. It does not validate the entire authentication/close path. Root must retain its normal outer finally: capture failed-current candidate where possible, run owned close, archive raw and source facts independently. The candidate itself cannot promise cleanup without that root wrapper. A post-dispatch HTTP error remains may-have-sent and is never replayed.

## Verification scope

Two timestamp-positive cases, one retained exact-tie rejection and the actual close-prefix check ran without live objects. Three actual-UI narrow drift cases ran in Node with synthetic DOM/state and zero network. No whole-suite rerun. All listed source hashes were checked before and after; `source-sha256.json` is the frozen scope. The original T1473 candidate and its first logs remain unchanged.

No concrete public-product modification is requested before the root's default regression. The unresolved exact-tie support and full asset guard are explicitly separated from tested current behavior.
