# Agent Automation Tools

## Identity and permissions

Run the installed `ai-presence` command from the project's own working directory.
The configured worker scope must be `project` or `project-session`. In the latter
case, the current Codex session environment must be available. No `--profile`,
`--worker` or `--project` override is accepted by `agent-control`.

Start an accepted labeled task first using `start-task --project /absolute/path
--task "TASK-ID description"`, then verify with `task-status`. Configuration and
enable operations require that active task. Disable remains available when idle.

These tools change feature settings, not global, task, native, remote or GUI
permissions. The global pause always wins. Humans retain those parent controls.
Mouse/keyboard configuration does not start a schedule or move/type/click; actual
execution still requires explicit one-invocation human confirmation in the GUI.
This is project isolation within a trusted OS account, not a security boundary
against malicious same-user processes that can edit files or change directory.

## Prompt Rules

Prepare a local JSON file containing editable fields, for example:

```json
{
  "thread_id": "EXACT_OBSERVED_SESSION",
  "trigger": "red_inactivity",
  "delay_minutes": 5,
  "text": "Continue the accepted task only if work remains.",
  "require_usage_available": true,
  "repeat_enabled": true,
  "repeat_interval_minutes": 10,
  "max_occurrences": 3
}
```

```bash
ai-presence --dry-run agent-control prompt-rules configure --rule-id resume-task --settings /absolute/path/prompt.json
ai-presence agent-control prompt-rules configure --rule-id resume-task --settings /absolute/path/prompt.json
ai-presence agent-control prompt-rules enable --rule-id resume-task
ai-presence agent-control prompt-rules disable --rule-id resume-task -m "Task completed; no further continuation requested"
```

New rules are created disabled. Configure preserves their current enabled state.
Enable/disable uses the same rearming logic as the GUI; unchanged configurations
preserve state. A native target must be an observed session of this same worker.
Never write counters, dispatch state or permissions into the JSON.

## Availability Recovery

Editable JSON fields are `thread_id`, `text` and `provider` (currently `codex`).
This operates on the unified availability rule, not separate five-hour/week rules.

```bash
ai-presence agent-control availability-recovery configure --settings /absolute/path/recovery.json
ai-presence agent-control availability-recovery enable
ai-presence agent-control availability-recovery disable -m "No accepted work remains"
```

## Mouse and Keyboard

Editable fields: `window_title`, `window_id`, `x_percent`, `y_percent`,
`delay_minutes`, `click`, `type_text`, `text`, `press_enter`, `trigger`,
`repeat_enabled`, `repeat_interval_minutes`, `max_sends`, `session_id`.
Existing numeric bounds, target validation and exact-session repeat rules apply.

```bash
ai-presence agent-control mouse-keyboard configure --settings /absolute/path/mouse.json
ai-presence agent-control mouse-keyboard enable
ai-presence agent-control mouse-keyboard disable -m "Cancel future physical-input automation"
```

Disabling saves the preference and the open GUI cancels pending input at its
next permission poll. GUI execution now requires the enabled setting to be
saved first. Already emitted input cannot be recalled.

## Inspection and dry-run

`ai-presence agent-control prompt-rules show` reports IDs, enabled flags and the
effective task gate, omitting saved text and session IDs. Settings files must be
JSON objects no larger than 16 KiB. Unknown fields and invalid types are rejected.
Use private files and never put secrets in prompts. Dry-run validates without
saving controls, sending notifications or dispatching input.

## Mandatory stop reports

```bash
ai-presence finish --project /absolute/path/to/project -m "Implemented and tested TASK-123; waiting for review"
ai-presence disable-current-automation -m "User requested no additional work"
ai-presence disable-current-prompt-rules -m "Task is complete"
```

The human administrative command `control disable task-automation` likewise
requires `-m`, reporting the current worker and the global scope of the pause.

An explicit nonblank message is mandatory (maximum 1200 characters). Before the
local stop, the command attempts the configured Discord point webhook, retaining
the current task label in the report. Existing point notification integrations
may also receive the report. Never include credentials or private unrelated data.

If delivery is missing, fails or is uncertain, the local stop still takes effect
and the command exits 2, with an explicit diagnostic. Do not retry blindly: the
message may have arrived even if acknowledgement failed. Inspect local task state
and report the notification failure to the human. Missing/blank reasons are
rejected before local changes. No guaranteed-delivery queue is implemented.

The ordinary Codex Stop lifecycle hook is not task completion; it remains silent.
Agents must explicitly call `finish` before ending accepted work. These tools do
not force an arbitrary agent to follow that instruction.
