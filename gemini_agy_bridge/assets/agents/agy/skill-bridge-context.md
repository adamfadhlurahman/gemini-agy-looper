---
name: bridge-context
description: Pack secret-redacted project context to the clipboard for Gemini (@agy-architect) using the agy-bridge workflow.
---

# Bridge Context

Follow the `agy-bridge` skill's **Prepare context** step: run `agy-looper pack-context --skeleton` (or `--changed`, `--around <file>`, or `--files` with 2-3 main entry points), then close with the `agy-bridge` **State-Driven Next-Prompt Handoff** block (Folder Mode: reference `.bridge/exchange/PROJECT_CONTEXT.md` with `@agy-architect`; Clipboard Mode: `Ctrl+V` into Gemini Web with `@agy-architect`).
