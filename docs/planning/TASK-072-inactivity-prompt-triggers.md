# Task 072 - Inactivity Prompt Triggers

## Request

Add Prompt Rule choices for an immediate prompt after the last real activity,
after canonical yellow inactivity and after canonical orange inactivity. The
request used "orange activity" once; the implementation treats it as orange
inactivity because orange is a protocol inactivity threshold.

## Semantics

- `after_delay` remains a delay measured from rule arming.
- `last_activity` uses the selected worker protocol's monitored clock as the
  event baseline. A zero-minute delay means immediately after that clock.
- `yellow_inactivity`, `orange_inactivity` and `red_inactivity` use the matching
  canonical protocol threshold added to the same monitored clock.
- The configured delay is added after the selected event. Zero is valid for
  event-based triggers; existing positive delays remain unchanged.
- A new canonical activity clock before dispatch invalidates the old deadline
  and rearms the rule from the new event.
- Repeat behavior remains confirmation-gated and does not synthesize presence.

## Compatibility

Existing `after_delay` and `red_inactivity` values remain valid without a
control-file migration. Unknown trigger values continue to fail closed.
Disabled rules retain their configured fields. Rule state remains isolated by
worker profile.

## Implementation

1. Extend the allowlisted trigger vocabulary and validation.
2. Replace the red-only event calculation with a protocol event strategy.
3. Allow zero delay while keeping repeat intervals positive.
4. Add the choices and event-specific status text to the tray.
5. Add unit tests for both protocols, rearming and persistence.
6. Update operator and AI-worker documentation and release metadata.

## Gates

- focused rule, control, tray and observer tests;
- full quality and Python 3.10-3.12 matrices;
- hosted CI on the exact candidate;
- verified Linux bundle and Debian package matrix;
- one explicitly authorized transactional upgrade from installed `0.15.0` to
  the final candidate, followed by service and tray stability checks;
- `develop` and `main` promotion only if every required gate passes.

## Safety Boundary

`dispatch_started` remains preliminary. These triggers do not bypass native
input, task-automation, exact-session, usage-availability or confirmation
gates. The scheduler never creates heartbeat or presence events to make a rule
eligible.

## Validation Record

On 2026-11-27, the local quality gate passed 411 tests in both the direct and
coverage runs, 87% total coverage, Ruff, mypy, shell syntax, package build and
`git diff --check`. An offscreen Qt construction check verified the exact
trigger values and the zero-minute minimum for event rules. Python and Debian
matrices, hosted CI, the authorized installed-runtime upgrade and branch
promotion remain separate gates.

The Python 3.10, 3.11 and 3.12 matrix subsequently passed all 411 tests. Hosted
`Quality` CI succeeded for candidate commit `30fa774`. The release gate
verified the candidate bundle and checksums, while `lintian` and the container
matrix installed, initialized schema 4, checked integrity and removed Debian
package `0.15.2-1` on Debian 12, Ubuntu 22.04 and Ubuntu 24.04. A final bundle
must still be rebuilt from the exact documentation commit before the authorized
runtime upgrade.

## Operational Upgrade

The single authorized `0.15.0 -> 0.15.2` transaction completed on 2026-11-27
with a persisted `completed` manifest and an explicit `0.15.0` rollback wheel.
The installed runtime reported `0.15.2`; schema 4 and SQLite integrity passed;
strict doctor status was `ok`; and the offscreen Qt preferences smoke check
passed. The monitor, reply observer, Prompt Rule observer and tray remained
active with zero restarts during the post-upgrade observation. The Prompt Rule
observer had been failed before the transaction; it was started once under the
new runtime and remained active.

## Promotion Record

On 2026-11-29, validated commit `bec5915` was fast-forwarded through `develop`
and `main`. Hosted `main` CI passed on Python 3.10, 3.11 and 3.12, and tag
`v0.15.2` was published at that commit. A clean extraction of the canonical
Linux archive passed its outer sidecar, all inner checksums and the offline
release verifier. Its SHA-256 is
`dbb651fdd8dcb769bcda2d1445b75e3a28ad4c92dac7ce44831dbf9651dccf64`.
Uploading those assets to a GitHub Release is a separate external publication
operation and was not part of this task.
