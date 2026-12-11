# Default regression 02: offline JS fixture follow-up

2026-12-11. HEAD before and after: `b4e22dbc409da8c14b8eb98fc9110e396e0754ff`.
All new runs were offline synthetic JS with mocked transport. No HTTP, browser, login, process control, Python suite, production source, cache, or historical evidence changes. Root owned the online session independently.

## Original failure retained

`var/daily-loop/default-regression02.log` reports `Ran 9067 tests in 513.107s`, `OK (skipped=7)`, then exits at `test_pet_synthesis_ui.js:150`: `Error: 无效移动会话`.
Its SHA-256 before and after this work is `a44c01535681a5e8131bb476829f4aa8ef03c3f87601027ea3e3999299dbd3c7`.

Command `node tests/js/test_pet_synthesis_ui.js` reproduced exit 1 before edits at the stable HEAD. Output is `default-regression02-original-repro.log`. This is a fixture incompatibility, not evidence of a product or concurrent-HEAD failure: the shared-gate positive case sent an empty move body and returned `{status:'received'}`, neither of which meets the actual movement contract.

`tests/js/test_pet_synthesis_ui.js` now uses standalone epoch 3, a valid owner actor target, and `{request_id:71,epoch:3}`. Mock fetch checks the serialized request. Both closed and open gate use that same valid movement body. The test still extracts and executes the production `beforePost`, calls real `LiveConnection.post`, asserts zero sends while blocked, and checks the reply and cleared movement uncertainty after success. No transport validation is bypassed. A scan of all JS `/api/move*` references and `.post()` calls found no other obsolete positive empty-body request; remaining empty-body cases intentionally assert pre-send rejection.

## Tail replay and second fixture failure

`default-regression02-js-tail.sh` is exactly the suffix of `scripts/test.sh` starting at `node tests/js/test_pet_synthesis_ui.js`, preceded only by offline identification, `set -eux`, and the repository working directory. Asset-condition branches and invocation flags are unchanged. Existing V8 `--no-sparkplug` platform workarounds occur before this restart point and were not edited or filtered from any executed branch. The suffix contains no Python invocation. Original `scripts/test.sh` SHA-256 remained `efaf5f96ba3c9ab1aa7d31260380a5b1e03eab28ee95947f126a8433f6eb8cf5`.

First command `sh docs/evidence/t1796-daily-ui-audit/default-regression02-js-tail.sh` exited 1 at `test_member_groups.js:187`, with `ReferenceError: GAME_CATALOG is not defined`; `default-regression02-js-tail.log` preserves it. That dispatch-only test creates `Object.create(GameplayUI.prototype)` without constructor/render resources and mocks post. New attack-flight painting exposed this incomplete fixture. The only fix in `tests/js/test_member_groups.js` is an instance-local no-op paint with an explanatory comment, consistent with existing attack-dispatch fixtures. Real `attack()`, selection revision/generation invalidation, exact sent actors, and cancellation assertions remain unchanged. Constructor/attack integration remains exercised by `test_attack_members_ui.js` (40 scenarios) and `test_daily_combat_safety.js` (24 groups), both in this successful tail run.

The identical tail command then exited **0**, running **69 Node invocations** through the final pet543 renderer. `default-regression02-js-tail-recheck.log` preserves full command traces and results. One existing optional original-asset comparison was skipped; no new skips were added. Final renderer completed 3000 full-canvas comparisons and 8 clipped directions.

## Handoff

Only two test source files changed: `tests/js/test_pet_synthesis_ui.js` and `tests/js/test_member_groups.js`. New evidence files share the `default-regression02-` prefix. `docs/CURRENT.md` was concurrently changed by root and is outside this agent's work. No commit was made. File digests and exit codes are recorded in `default-regression02-fixture-manifest.json`.
