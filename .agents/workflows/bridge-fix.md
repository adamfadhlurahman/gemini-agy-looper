---
description: Pull and apply .bridge/FIX_BLUEPRINT.md root-cause patch.
---

Follow the `agy-bridge` skill's **Apply fix** SOP: pull via `agy-looper pull-fix` (fallback `python .bridge/run.py pull-fix`), patch only the listed target files, run `agy-looper verify`, and update `.bridge/STATE.md` (<= 40 lines).
