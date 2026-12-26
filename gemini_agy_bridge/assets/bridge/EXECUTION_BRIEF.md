# EXECUTION_BRIEF

## Goal
- Describe the concrete deliverable in 1-2 sentences.

## Out of Scope
- List 1-3 items NOT to touch or build in this slice (prevents scope creep).

## Target Files
- `path/to/file.py` - what changes here.

## Contracts / Schemas
- Define exact function signatures, CLI flags, data schemas, or API shapes.
- For UI slices, reference `.bridge/exchange/DESIGN_TOKENS.md` (and `Design Spec Source` if set) using local `antislop` rules; focus on UX flows, hierarchy, responsiveness, and required states (`loading`, `empty`, `error`, `disabled`, `focus-visible`).

## Security Invariants
- List 1-3 security rules for this feature (e.g., RLS `auth.uid() = user_id`, no secrets in `NEXT_PUBLIC_`, server-side webhook verification), or write `N/A - pure local refactor`.

## Constraints
- List hard limits (e.g., stdlib-only, max line/token limits, backwards compatibility).

## Verification Command
```bash
# Exact command that must pass 100% before finishing
```
