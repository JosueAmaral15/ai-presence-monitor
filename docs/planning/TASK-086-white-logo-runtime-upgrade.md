# Task 086 - White Logo and Runtime Upgrade 0.15.6

## Authorized scope

Replace the logo's green marks with white, preserving its dark background and
yellow accent. Upgrade the installed runtime with the validated desktop changes
from Tasks 083-085 and restart the tray so they become available to the user.

## Action plan

1. Inspect the current icon, installed version, services and available storage.
2. Edit the packaged and documentation icons and update the fallback icon.
3. Set version 0.15.6 and document the included desktop improvements.
4. Run the quality checks and build a clean, identifiable candidate package.
5. Verify the retained 0.15.5 recovery artifact and perform upgrade dry-run.
6. Execute one authorized transactional upgrade and restart the tray.
7. Validate schema, hooks, services, tray and installed image/code; commit and
   push the session evidence. Record any remaining publication gates separately.

## Data preservation

Keep the current database and user configuration. Retain the updater's required
recovery artifact and snapshot. Do not execute a manual database rollback.

## Status

In progress. Runtime installation and service checks are required before closing.

The generated white-mark icon was inspected at its packaged 256x256 size and
copied identically to the application and documentation assets. Its dark
background and yellow accent remain. The fallback uses white with dark text.
The first test run caught stale Debian version metadata; this was corrected
before building or installing anything.
