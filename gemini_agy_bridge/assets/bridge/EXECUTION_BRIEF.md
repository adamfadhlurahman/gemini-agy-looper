# EXECUTION_BRIEF

## Goal
- Describe the concrete deliverable in 1-2 sentences.

## Out of Scope
- List 1-3 items NOT to touch or build in this slice (prevents scope creep).

## Target Files
- `path/to/file.py` - what changes here.

## Pre-Staged by Gemini (Optional)
- Assets/copy/SVG/seed JSON/SQL drafts already prepared (e.g., images saved directly by user to `public/images/` or inline text below).
- Recommended AGY Tools: `<max 1-3 relevant tools from AVAILABLE_TOOLS.md, or none>`

## Contracts / Schemas
- Define exact function signatures, CLI flags, data schemas, or API shapes.
- For UI slices, reference `.bridge/exchange/DESIGN_TOKENS.md` (and `Design Spec Source` if set) using local `antislop` rules; focus on UX flows, hierarchy, responsiveness, and required states (`loading`, `empty`, `error`, `disabled`, `focus-visible`).

## Security Invariants
- List 1-3 security rules for this feature (e.g., RLS `auth.uid() = user_id`, no secrets in `NEXT_PUBLIC_`, server-side webhook verification), or write `N/A - pure local refactor`.

## Constraints
- List hard limits (e.g., stdlib-only, max line/token limits, backwards compatibility).
- For forms/writes/APIs, include a double-submit guard (disable while submitting + backend uniqueness/idempotency where needed).

## Verification Command
```bash
# Exact command covering happy path + at least 1-2 negative/edge cases (invalid input, unauthorized, duplicate submit)
```
