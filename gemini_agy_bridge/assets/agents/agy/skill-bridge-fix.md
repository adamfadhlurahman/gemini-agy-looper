---
name: bridge-fix
description: Pull and apply .bridge/exchange/FIX_BLUEPRINT.md root-cause patches, verify, and update .bridge/exchange/STATE.md.
---

# Bridge Fix

Follow the `agy-bridge` skill's **Apply fix** SOP: pull via `agy-looper pull-fix` (fallback `python .bridge/run.py pull-fix`), patch only the listed target files, run `agy-looper verify`, update `.bridge/exchange/STATE.md` (<= 40 lines), and close with the `agy-bridge` **State-Driven Next-Prompt Handoff** block (auto-run `pack-state --review` first on pass).
