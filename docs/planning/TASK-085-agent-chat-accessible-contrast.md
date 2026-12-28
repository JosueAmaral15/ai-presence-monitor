# Task 085 - Accessible Agent Chat Contrast

## Problem

Agent Chat assigns light green and light gray backgrounds to human and agent
messages but inherits the text color from the operating-system theme. Under a
dark theme that inherited color can be white, producing unreadable light-on-
light message rows.

## Plan

1. Centralize the human, agent and selected-message color pairs as explicit
   constants instead of inheriting foreground colors from Qt.
2. Apply both background and foreground to every transcript message. Preserve
   alignment and all existing message, Discord and delivery-state text.
3. Add an explicit selected-item style so keyboard and mouse selection remains
   readable independently of the desktop palette.
4. Add deterministic WCAG contrast tests. Normal-size text must meet at least
   the WCAG AA ratio of 4.5:1 in every defined state.
5. Exercise the real Agent Chat dialog offscreen with isolated configuration
   and inspect the resulting screenshot for nonblank content, stable layout and
   expected colors.
6. Run focused tests, Ruff, mypy, strict documentation, full tests and coverage.

## Boundaries

- No chat content, persistence, synchronization, Discord or Codex transport
  semantics change.
- No system-wide Qt theme is overridden.
- This task corrects the existing desktop dialog; it does not redesign Agent
  Chat or introduce a new frontend framework.

## Completion evidence

On 2026-12-28, the agent, human and selected-message pairs measured 13.58:1,
10.40:1 and 6.39:1 respectively. An isolated 796x796 Qt render contained both
synthetic roles without overlap or clipping, and pixel inspection found every
exact foreground and background color in the rendered rows. The complete 576
test suite passed with 87% aggregate coverage. Ruff, mypy, strict MkDocs,
sdist, wheel and whitespace checks passed. The visual fixture used an isolated
database and did not read or modify production chat content.
