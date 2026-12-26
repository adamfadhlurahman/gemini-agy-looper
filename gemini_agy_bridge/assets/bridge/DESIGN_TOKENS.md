# DESIGN_TOKENS (<= 40 lines)

> Source of truth for UI consistency across briefs. Keep concise; update only when the visual system changes.
> For reference URLs/screenshots/recordings, extract locally in AGY (`antislop-pixel` -> `design.md`) and point below. Do NOT clone `antislop` into Gemini.

## Direction & Spec Pointer
- Design Spec Source: `<path/to/design.md>` (optional measured spec from `antislop-pixel` Output B)
- Design Read: `<page kind>` for `<audience>`, `<visual language>`
- Dial: ENERGY `<1-3>` / RHYTHM `<1-3>` / MOTION `<1-3>`
- Theme: `<light|dark|toggle>` | Identity Motif: `<motif>`

## Brand & Palette
- Primary: `#` (usage: primary CTA, active nav)
- Secondary / Accent: `#` (usage: highlights, badges)
- Surface / Background: Light `#` | Dark `#`
- Text: Primary `#` | Muted `#` (min WCAG AA 4.5:1)
- Semantic: Success `#` | Warning `#` | Danger `#`

## Typography & Scale
- Heading Font: `<font>` | Body Font: `<font>` | Mono: `<font>`
- Scale: H1 `32-40px`, H2 `24px`, Body `15-16px`, Caption `12-13px`

## Layout & Components
- Spacing Unit: `4px/8px` | Max Content Width: `1200px`
- Radius: Card `12px`, Button/Input `8px`, Pill `9999px`
- Elevation / Border: `1px solid` subtle borders (avoid heavy drop shadows)
- Core States Required: `loading`, `empty`, `error`, `disabled`, `focus-visible`
