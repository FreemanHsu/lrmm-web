# T1038 · T1036/T1037 integration cross-review

Reviewed `6b74d394` (backend) and `7485a8f9` (UI) against common base `544116fa`, using `docs/tasks/T1034-moving-weaken-contract.md`. **No substantive defect or integration blocker found in the reviewed change.** This is a focused code/contract review and offline recheck, not normal-browser or live-server acceptance.

## Contract checks

| Concern | Finding and evidence |
|---|---|
| Strict9 request/revision | `_cast_monster_target` requires exactly skill/level/mp/target_motion_revision for9, exactly the original three fields for4/10. `type(v) is int` rejects bool/float; revision must be0..9007199254740991. `_monster_stun_selection` independently requires current entity revision to be a strict integer in that range and equal the requested value. Static9 also requires it; absent revision cannot select a legacy bypass. Target remains the original three-field identity. |
| Position shape/range | For9, C and any required T must both be strict u8 lists. Static no-T/no-deadline entries remain valid; deadline without T rejects. Stationary owner uses reported owner C versus monster C and the existing profile range; monster T, local interpolation or elapsed time do not grant range. The profile still represents a request qualification, not a promise about server execution. |
| Same-value ABA / both locks | Full request validation and initial selection remain inside shared `request_lock`. Final sender guard remains within the existing real `Connection` lock and reruns selection against the frozen full preimage. New expected revision covers browser-to-reservation same-value78/ABA/6E; existing frozen target includes revision and covers reservation-to-write. Timing and independent partial observation metadata remain excluded, without dropping authoritative motion fields. Original sender/codec/lock order is unchanged. |
| Existing T970 behavior | The new moving-target rejection is inside the owner-nonstationary branch and only rejects a nonstationary target. A stationary target still reaches the existing owner motion proof/collision/native envelope checks. No global `skill9 && owner C==T` restriction was added. |
|4/10 isolation | Both keep old expected shape and stationary-monster gate. Their already-required equal C/T makes the added owner-branch target check inert for valid old inputs. UI has explicit `skill===9` branches for report shape, revision, preview/body and wording; no dynamic skill/profile selector or control-group target source is introduced. |
| Write-after motion / receipts | `_monster_stun_current` is unchanged: it checks operation ownership, entry/owner context, learned profile, target identity and observation context, not frozen position/revision. Receipt observers do not re-run selection after write. Later78/6E motion and same-generation death therefore preserve original MP+99 evidence; target replacement/removal or owner/connection replacement still invalidates the relevant operation. No skill5 damage/HP semantics were imported. |
| Deduplication | Exact original intent comparison includes expected revision. Reusing the same ID with a different revision rejects; an identical already-submitted intent returns its cached receipt and sends nothing, even when the target has since moved. This is consistent with receipt identity remaining independent of subsequent motion. |
| UI frozen preview | The preview stores scalar `targetMotionRevision`, includes it in `positionStamp`, and `previewValid` compares it to the current strict report. `confirm` uses the captured token value in expected, not a new confirm-time revision. Same-value/ABA motion therefore cancels an unsent preview instead of silently refreshing its authorization. |
| UI post-write ownership | Flight/receipt code is unchanged and does not add revision to receipt identity. Entity motion/death can invalidate preview but does not clear flight. Existing serial/epoch/stream/world/actor guards, terminal-over-pending behavior, event-before-HTTP behavior, historical receipts and one-refresh semantics still bound late responses. New tests exercise moving-target variants of these cases. |

## Source/test review

Read the modified product functions and their surrounding original selection, final-write, ownership/recovery, observation, preview, receipt, sync and HTTP-response code. Read the12 new backend test methods, changed fixture request construction and the new UI cases rather than relying only on task-note totals.

The backend mutation helpers really dispatch78/6E through the existing `on_packet`, retaining production revision changes. Request-lock tests hold `request_lock` before submitting; write-window tests hold the actual `Connection.lock`. The sender is the existing production guarded fixed9 sender with an in-memory writer, and resulting framed bytes are decoded and compared with the original9 codec. These are meaningful offline concurrency/encoding checks, not a mocked success sender. Static-target owner-motion regression uses original72→75 qualification and tests4/9/10.

UI direct component tests use synthetic DOM/transport and projected revisions. The owner-motion integration harness also exercises the normal entity dispatcher before UI invalidation. They are not raw network or normal Chrome evidence, and the child task notes correctly preserve that distinction.

## Independent focused checks run

Before and after the Python check, compared these working-tree files byte-for-byte to the requested commit blobs: backend product, new moving tests,9fixture, owner-motion fixture; UI product, weaken UI tests, motion UI tests, shared integration fixture. All matched. Root had integrated the reviewed bytes by this point; no checkout, patch, repository edit or temporary product copy was made.

- `test_owner_weaken_moving_session`: all12 methods passed.
- `test_owner_motion_commands_integration.OwnerMotionIntegrationTests.test_remaining_envelope_each_profile_writes_once_and_confirms`: passed, covering4/9/10. Total Python13 tests,0 failures/errors.
- `node tests/js/test_owner_weaken_ui.js`:19 groups passed.
- `node tests/js/test_owner_motion_ui.js`:20 groups passed.

Python used `-B` and `PYTHONDONTWRITEBYTECODE=1`; tests used existing offline fixtures. No gateway/HTTP/real account/database/browser/shared cache operation was performed. Did not repeat the default suite or root's normal-page checks.

## Integration limits

The mandatory fourth expected field deliberately rejects old three-field9 clients/drivers before any skill frame. Root's planned browser-driver compatibility update and normal-page validation remain necessary deployment work; this is the intended contract, not a newly found product regression. This review does not certify the current loaded runtime, actual moving-monster9 server outcome or timing/AI behavior. Existing queued server motion remains unobservable; a reported-range request may still receive a real refusal.

Only `/private/tmp/t1038-integration-review.md` was written by this review. No changes requested from the two implementation commits.
