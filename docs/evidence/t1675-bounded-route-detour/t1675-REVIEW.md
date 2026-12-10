# T1675 — bounded single-owner planning candidate

Candidate only; no browser, HTTP, game action, authentication, public-source edit or Git change. Root must review/install. T1670 actual remains failed and unchanged.

## Files and installation

- `candidate/tests/browser/test_map113_live.py`: replace the existing driver after review.
- `candidate/tests/unit/test_map023_bounded_detour.py`: repository-discoverable pure regression. It uses only tracked `docs/evidence/t1670-map023-approach/{PINS.json,report.json.gz,execution-sources.tar.gz}` and the installed driver; no `var` imports. It verifies archived SHA and three selected execution members, AST-extracts PLAN/Flow, runs original navigation under Node in an automatically removed temporary directory. It never imports a live entry point.
- `candidate.patch`: those two changes. Public original driver SHA `3a56d1364a6fc632c13590beb8f5cbf1946bac29f94776a6cbc1a4612ada6b30`.

After installation: `python3 -m unittest discover -s tests/unit -p test_map023_bounded_detour.py -v` (Node required). Local candidate run used the same module with only ROOT/DRIVER paths assigned to repository/candidate; `public-check01.log` records both tests passing. No new failed check was observed; first-run logs retained.

## Narrow behavior

Default PLAN and all its old candidate sets run first and are unchanged. Exceptional search requires literal `allow_bounded_detour === true`, one owner motion/simulation member and no active pet. It also requires the local completed endpoint equal the last actual reported target. At most eight adjacent cells are examined. The first command must be exactly one neighboring step, interior metadata (<100), and pass the existing `checked()` path, identity and native bounds (17 local /49 reported points). No original state or navigation flags are modified.

For each eligible side-step, planning alone assumes a subsequent legitimate75 reports C as the previous target and T as the side-step; it proves some ordinary ≤8-step plan using the original navigation. Both native paths and original metadata still pass, and that second target has strictly less remaining cost than the original position. The returned `planning_only` record explicitly states `predicted_only:true` and `second_dispatched:false`.

Only Flow mode023 enables this option. It consumes a per-map allowance BEFORE the first write, records the complete plan, and dispatches only the original normal `worldPreview.command(plan.goal,plan.options)` with the first body's exact actors. An uncertain/failed write never restores the allowance. The next loop uses actual state and ordinary planning; no predicted second request is sent. Original 140/1800 total limits, entry/cleanup and complete asset callback are unchanged. Seven other Flow methods remain AST identical.

## Actual927 offline result

Original actual927 reported C=(111,143),T=(116,142); local completed endpoint=(116,142) is the reviewed local-animation condition, not a server-arrival assertion. Both original candidate families fail: all A* prefixes fail the exact reported native path; the four otherwise-safe adjacent cells increase remaining cost. T1672 retains the complete diagnosis/input/source hashes.

Explicit candidate now chooses (117,142): first local path2/reported7 points; remaining135.35533905932732→135.7695526217004. The planning-only next short target=(116,134) has both paths9 points and remaining127.3553390593273. Independently invoking the OLD PLAN against this clearly synthetic future75 produces that same second target. It is not an actual packet, future66 or permission to skip the next real guard.

Seven Node checks passed, including default/false/nonboolean refusal, active pet/unfinished local/wrong generation refusal, immutable inputs, and all12 original ordinary starts with absent/false/true option (36 exact old-output comparisons). Five extracted Flow checks passed: first-only normal dispatch; uncertain dispatch consumes per-map allowance; other mode refuses exceptional result; ordinary old dispatch unaffected; no candidate means zero write. The two public-discover tests wrap these same bounded checks; no additional live acceptance is claimed.

## Boundaries

A new genuine66 may reset reported C to saved T=(116,142) and avoid this old obstacle without using a side-step. Such a future successful run must not be described as actual validation of this exceptional branch. Current collision/NPC changes or missing future75 may invalidate the predicted continuation; stop under the unchanged guards. This does not repair HP/MP persistence, prove server arrival, change protocol/path/metadata rules, or expand the account/map/route budget.
