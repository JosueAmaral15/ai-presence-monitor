# Agensi Eligibility Record - AI Presence Monitor Operations Pack

This file is review material and is not part of the upload package. Values
that the Agensi upload form supports but the portable Codex skill schema does
not support remain here instead of being embedded in `SKILL.md` frontmatter.

## Current status

**Not submission-ready under the current Agensi delivery policy.** The pack
operates an AI Presence Monitor runtime that must already be installed on the
buyer's computer. Agensi currently delivers skills through MCP and does not
accept a skill that depends on a separately installed local plugin, hook, or
runtime that the skill itself cannot provide.

Keep the pack for local agent use and compatibility testing. Reassess only if
Agensi adds local-runtime integration support or the skills are redesigned to
produce a useful result without AI Presence Monitor.

## Proposed metadata for a future eligible listing

- **Pack name**: AI Presence Monitor Operations Pack
- **Version**: 1.1.0
- **Summary**: Operate an existing AI Presence Monitor installation with
  project-scoped lifecycle, correlated human questions and guarded native
  continuation.
- **Tags**: AI operations, monitoring, human in the loop, Codex, Discord,
  developer tools

## Use cases

- Register the start and finish of AI work against the correct local project.
- Use lifecycle hooks or evidence-backed fallback activity without generating
  timer-only presence.
- Ask a blocking question through the configured Discord fallback and route an
  allowed direct reply to the exact originating session.
- Publish explicit agent results to the local and Discord transcript.
- Continue a documented next task after checking authorization, blockers and
  exact-session identity.
- Distinguish transport initiation from later confirmed session activity.

## Required access and limitations

The buyer needs a separately installed and configured AI Presence Monitor
runtime and an agent capable of running local commands. The pack does not
install the product, provide Discord credentials, enable automation or grant
permission to send input. Compatibility must be claimed only for agent/runtime
combinations that have been tested.

## Publication boundary

Keep this listing local until the owner explicitly authorizes account use,
pricing, payout setup and upload. Verify the proposed pack name is still unique
at submission time. Recheck the marketplace eligibility and off-platform-link
rules immediately before packaging. Do not use unverified compatibility,
traffic or earnings claims in the listing.
