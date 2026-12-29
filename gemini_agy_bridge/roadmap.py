"""Progressive-disclosure SDLC roadmap & checklist generator (stdlib only)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import re


@dataclass(frozen=True)
class RoadmapPhase:
    index: int
    title: str
    goal: str
    items: tuple[tuple[str, str], ...]


PROFILES: dict[str, str] = {
    "web-fullstack": "Full-stack web apps (Next.js/React/Vite + API + DB)",
    "api-backend": "Backend services & APIs (FastAPI/Express/Go/REST/GraphQL)",
    "cli-script": "CLI tools, scrapers, and local automation scripts",
    "mobile-app": "Mobile apps (Flutter / React Native / Expo)",
    "data-ai": "Data pipelines, analytics, ML, and AI agent workflows",
    "landing-static": "Marketing sites, portfolios, and static docs (lean)",
    "creative-media": "Video editing, CapCut/FFmpeg/Remotion, design & social media (non-coding)",
    "docs-office": "Word/PDF/PPTX/Excel documents, reports, and research decks (non-coding)",
}


def _build_phases(profile: str) -> tuple[RoadmapPhase, ...]:
    """Return tailored end-to-end SDLC phases for the selected project profile."""
    if profile == "creative-media":
        return (
            RoadmapPhase(
                0,
                "Concept, Audience & Rules",
                "Lock the creative angle, platform limits, and deliverable specs before editing.",
                (
                    ("P0.1", "Define target audience, hook/angle, and core message"),
                    ("P0.2", "List platform, contest, or client rules (aspect ratio, duration, 0% Pro, hashtags)"),
                    ("P0.3", "Confirm target playback app (e.g., CapCut Mobile, TikTok, Reels, YouTube)"),
                ),
            ),
            RoadmapPhase(
                1,
                "Style Lock & Source Assets",
                "Lock reusable visual/audio rules inside STYLE_LOCK.md and organize raw media.",
                (
                    ("P1.1", "Populate `.bridge/exchange/STYLE_LOCK.md` (fonts, safe zone, tone, pacing, rules)"),
                    ("P1.2", "Collect & verify source footage, audio, logos, and licensed/free assets"),
                ),
            ),
            RoadmapPhase(
                2,
                "Rough Cut & Core Build",
                "Assemble the core story, pacing, overlays, and captions via 5-block briefs.",
                (
                    ("P2.1", "Assemble sequence/script/timeline covering full structure"),
                    ("P2.2", "Apply typography, safe zones, transitions, and audio mix per `STYLE_LOCK.md`"),
                ),
            ),
            RoadmapPhase(
                3,
                "Perceptual Polish & Target-App Reality Check",
                "Pass BOTH human feel review and real playback inside the target app.",
                (
                    ("P3.1", "Perceptual / End-User Gate: check pacing, readability, contrast, and anti-AI-slop feel"),
                    ("P3.2", "Target-App Reality Check (`APPROVED_SHIP`): open & inspect inside real target app/phone"),
                ),
            ),
            RoadmapPhase(
                4,
                "Final Export & Delivery",
                "Export clean deliverable, copy/metadata, and archive source draft.",
                (
                    ("P4.1", "Export final deliverable and confirm audio/sync/file size on target device"),
                    ("P4.2", "Prepare caption, title, hashtags, or handoff notes and keep source draft backup"),
                ),
            ),
        )

    if profile == "docs-office":
        return (
            RoadmapPhase(
                0,
                "Brief, Audience & Required Format",
                "Clarify reader, purpose, page/slide limit, and submission format.",
                (
                    ("P0.1", "Confirm reader/reviewer, objective, and required output format (DOCX/PDF/PPTX/XLSX)"),
                    ("P0.2", "Collect formatting rules (margins, font, citation style, page/slide cap)"),
                ),
            ),
            RoadmapPhase(
                1,
                "Source Verification & Style Lock",
                "Anchor every claim to real source documents and lock reusable rules.",
                (
                    ("P1.1", "Populate `.bridge/exchange/STYLE_LOCK.md` (tone, margins, fonts, citations, rules)"),
                    ("P1.2", "Verify all input PDFs/spreadsheets/references (never place secrets/private IDs in folder)"),
                ),
            ),
            RoadmapPhase(
                2,
                "Outline & Draft Build",
                "Build clean structure, tables, charts, and prose via 5-block briefs.",
                (
                    ("P2.1", "Lock outline/slide cadence and key evidence per section"),
                    ("P2.2", "Generate full draft with grounded numbers, citations, and consistent formatting"),
                ),
            ),
            RoadmapPhase(
                3,
                "Readability & Target-App Reality Check",
                "Audit prose, accuracy, and real rendering inside Word/PowerPoint/Excel/PDF.",
                (
                    ("P3.1", "Perceptual / End-User Gate: verify prose flow, zero AI-slop, numbers & citations match sources"),
                    ("P3.2", "Target-App Reality Check (`APPROVED_SHIP`): open & inspect rendered pages/slides in real target app"),
                ),
            ),
            RoadmapPhase(
                4,
                "Final Proof & Delivery",
                "Deliver final exported file and preserve editable source.",
                (
                    ("P4.1", "Export final PDF/DOCX/PPTX/XLSX and verify zero clipping, orphan headers, or broken links"),
                    ("P4.2", "Archive editable master copy cleanly"),
                ),
            ),
        )

    if profile == "landing-static":
        return (
            RoadmapPhase(
                0,
                "Discovery & Scope",
                "Lock audience, core message, and page sections before designing.",
                (
                    ("P0.1", "Define target audience, primary CTA, and single conversion goal"),
                    ("P0.2", "List MVP pages/sections vs deferred nice-to-haves"),
                    ("P0.3", "Confirm visual style direction, brand colors, and mobile-first priority"),
                ),
            ),
            RoadmapPhase(
                1,
                "Architecture & Assets",
                "Pick a fast, simple static stack and media plan.",
                (
                    ("P1.1", "Select lightweight stack (Astro/Vite/Next static/HTML+CSS) & folder layout"),
                    ("P1.2", "Inventory real copy, images, icons, and font pairing (no placeholder lore)"),
                    ("P1.3", "Define responsive breakpoints (mobile, tablet, desktop) & SEO metadata"),
                ),
            ),
            RoadmapPhase(
                2,
                "Prep & Environment",
                "Keep repo clean and repeatable from commit one.",
                (
                    ("P2.1", "Initialize Git, `.gitignore`, `.geminiignore`, and `.antigravityignore`"),
                    ("P2.2", "Configure lint/format/build command and verify local preview runs"),
                ),
            ),
            RoadmapPhase(
                3,
                "Security & Privacy Baseline",
                "Protect forms, third-party embeds, and visitor privacy.",
                (
                    ("P3.1", "Ensure zero secrets/API keys exist in client-side bundles or Git history"),
                    ("P3.2", "Validate & spam-protect any contact form or external webhook endpoint"),
                    ("P3.3", "Audit third-party scripts/fonts and add basic CSP/security headers on host"),
                ),
            ),
            RoadmapPhase(
                4,
                "Vertical-Slice Build",
                "Build section by section via EXECUTION_BRIEF.md -> verify.",
                (
                    ("P4.1", "Build layout shell (nav, footer, typography tokens, theme variables)"),
                    ("P4.2", "Implement core sections with real content and responsive images"),
                    ("P4.3", "Add interactive states (menu toggle, modal, form validation feedback)"),
                ),
            ),
            RoadmapPhase(
                5,
                "QA, Edge Cases & UX Polish",
                "Check speed, accessibility, and mobile overflow before launch.",
                (
                    ("P5.1", "Test mobile/tablet/desktop viewports for clipping, wrap, and overflow"),
                    ("P5.2", "Verify WCAG AA color contrast, keyboard focus states, and alt text"),
                    ("P5.3", "Confirm broken links = 0, Open Graph tags work, and build succeeds cleanly"),
                ),
            ),
            RoadmapPhase(
                6,
                "Deploy & Launch",
                "Ship reliably with rollback path.",
                (
                    ("P6.1", "Deploy to host (Cloudflare/Vercel/Netlify/GitHub Pages) with HTTPS"),
                    ("P6.2", "Verify custom domain, redirects, and live form/CTA smoke test"),
                    ("P6.3", "Confirm README documents local dev, build command, and deploy target"),
                ),
            ),
        )

    phase_0 = RoadmapPhase(
        0,
        "Discovery & Scope",
        "Clarify what to build and what to defer before writing code.",
        (
            ("P0.1", "Define core problem, target user, and primary success outcome"),
            ("P0.2", "Separate MVP features (must ship) from later ideas (out of scope)"),
            ("P0.3", "List constraints (budget, hosting, deadline, offline/local requirements)"),
            ("P0.4", "Write measurable acceptance criteria for the core user flow"),
        ),
    )

    if profile == "cli-script":
        p1_items = (
            ("P1.1", "Choose runtime & stdlib-first dependencies (avoid unnecessary packages)"),
            ("P1.2", "Define CLI flags, input formats, output schema, and exit codes"),
            ("P1.3", "Map folder layout and error/retry strategy for external I/O or APIs"),
        )
        p3_items = (
            ("P3.1", "Load secrets only from environment variables (`.env` gitignored, `.env.example` committed)"),
            ("P3.2", "Validate file paths & CLI arguments (prevent path traversal or command injection)"),
            ("P3.3", "Ensure logs/stdout never dump tokens, PII, or raw credentials"),
            ("P3.4", "Add timeouts & safe retry bounds on all subprocess/network calls"),
        )
        p4_items = (
            ("P4.1", "Build core happy-path module with clean, testable functions"),
            ("P4.2", "Wire CLI parser, help text, and actionable error messages"),
            ("P4.3", "Handle edge cases (empty input, missing files, UTF-8/UTF-16, interrupts)"),
        )
        p5_items = (
            ("P5.1", "Add unit tests for happy path, invalid input, and failure exit codes"),
            ("P5.2", "Test cross-platform paths/encoding (Windows & POSIX if applicable)"),
            ("P5.3", "Verify dry-run or safe rollback behavior for destructive operations"),
        )
        p6_items = (
            ("P6.1", "Pin package metadata (`pyproject.toml` / `package.json`) and entry point"),
            ("P6.2", "Add CI test check on push/PR across target OS/runtime versions"),
            ("P6.3", "Verify clean install & uninstall instructions in a fresh environment"),
        )
    elif profile == "api-backend":
        p1_items = (
            ("P1.1", "Pick backend stack, DB engine (never local SQLite on serverless), and routes/service/repo boundaries"),
            ("P1.2", "Design data schema, keys, indexes, RLS/authz model, and migration strategy"),
            ("P1.3", "Specify API endpoints, request/response schemas, status codes, and error envelope"),
            ("P1.4", "Choose hosting/proxy (rate limiting, WAF/edge) and auth/session/RBAC lifecycle"),
        )
        p3_items = (
            ("P3.1", "Validate all inputs server-side, enforce object-level authz (anti-IDOR), and enable DB RLS if Supabase"),
            ("P3.2", "Keep secrets/service_role server-side only; verify webhooks/payments strictly on the server"),
            ("P3.3", "Set CORS allowlist (never `*` with credentials), rate limits, security headers, and parameterized SQL"),
            ("P3.4", "Verify new packages before install (anti-slopsquatting), disable DEBUG, and redact PII from logs"),
            ("P3.5", "Run `agy-looper audit` and resolve all CRITICAL/HIGH findings before deploy"),
        )
        p4_items = (
            ("P4.1", "Implement DB schema, migrations, and seed/fixture data"),
            ("P4.2", "Build vertical-slice endpoints (auth -> core CRUD -> business logic) via briefs"),
            ("P4.3", "Add consistent error handling, request IDs, and idempotency for critical writes"),
        )
        p5_items = (
            ("P5.1", "Write unit tests for business rules and integration tests for API endpoints"),
            ("P5.2", "Test auth failure (401/403), invalid input (400/422), missing records (404), and conflicts"),
            ("P5.3", "Check query count/pagination limits so endpoints stay fast under load"),
        )
        p6_items = (
            ("P6.1", "Configure production env vars, secrets manager, and non-debug runtime"),
            ("P6.2", "Add `/health` & readiness checks, structured logs, and error monitoring"),
            ("P6.3", "Automate CI tests + safe DB migration/rollback and backup schedule"),
        )
    elif profile == "mobile-app":
        p1_items = (
            ("P1.1", "Pick framework (Flutter/React Native/Expo), state management, and folder layout"),
            ("P1.2", "Map navigation graph, core screens, and offline/cache behavior"),
            ("P1.3", "Define backend API/auth contract, DB/storage (no local SQLite as server DB), and proxy for paid APIs"),
        )
        p3_items = (
            ("P3.1", "Store tokens in OS secure storage (Keychain/Keystore), never plain AsyncStorage"),
            ("P3.2", "Avoid embedding private API keys in app bundle; proxy privileged calls via backend"),
            ("P3.3", "Request only minimal OS permissions with clear user prompts"),
            ("P3.4", "Enforce HTTPS everywhere and redact PII from crash reports/logs"),
        )
        p4_items = (
            ("P4.1", "Build navigation shell, theme tokens, and reusable UI primitives"),
            ("P4.2", "Implement auth & core feature screens end-to-end (API + loading/empty/error states)"),
            ("P4.3", "Handle offline/poor-network states, retry UI, and safe form validation"),
        )
        p5_items = (
            ("P5.1", "Write unit/widget tests for core flows and state transitions"),
            ("P5.2", "Test on small & large screen sizes, safe areas, keyboard overlap, and dark mode"),
            ("P5.3", "Check accessibility labels, touch target sizes (>= 44pt), and contrast"),
        )
        p6_items = (
            ("P6.1", "Configure build flavors/env (dev/staging/prod), app icon, splash, and versioning"),
            ("P6.2", "Run release build check & privacy policy / store permission disclosure audit"),
            ("P6.3", "Verify crash reporting, OTA/update plan, and rollback strategy"),
        )
    elif profile == "data-ai":
        p1_items = (
            ("P1.1", "Define data sources, privacy classification (PII?), and storage layout"),
            ("P1.2", "Specify input/output data contract (schema, types, null rules, freshness)"),
            ("P1.3", "Choose baseline method/model, eval metrics, and cost/latency budget"),
        )
        p3_items = (
            ("P3.1", "Keep raw private datasets (`.csv`/`.xlsx`/`.db`/`.parquet`) out of Git & LLM context"),
            ("P3.2", "Isolate API keys/credentials in env vars and enforce redaction on logs/traces"),
            ("P3.3", "Guard against prompt injection, unbounded token loops, and unsafe tool execution"),
            ("P3.4", "Document data retention, anonymization, and access scope"),
        )
        p4_items = (
            ("P4.1", "Build deterministic ingestion + validation pipeline (fail loud on bad schema)"),
            ("P4.2", "Implement reproducible baseline transform/model/agent flow with fixed seeds"),
            ("P4.3", "Add caching/checkpointing so reruns do not waste API quota or compute"),
        )
        p5_items = (
            ("P5.1", "Add automated data-quality assertions (nulls, duplicates, ranges, row counts)"),
            ("P5.2", "Run eval set comparing outputs against baseline and edge/adversarial cases"),
            ("P5.3", "Track latency, token/API cost per run, and error failure modes"),
        )
        p6_items = (
            ("P6.1", "Pin environment versions (`requirements.txt`/`uv.lock`/Dockerfile) for reproducibility"),
            ("P6.2", "Add scheduled run monitoring, alerting on schema drift, and budget caps"),
            ("P6.3", "Document lineage, eval scores, and rerun/rollback steps"),
        )
    else:  # web-fullstack
        p1_items = (
            ("P1.1", "Choose DB consciously (SQLite local-only vs Supabase/Neon/Postgres; never local SQLite on serverless)"),
            ("P1.2", "Choose hosting/edge (Vercel/Cloudflare Pages, WAF/rate limit for public forms, R2 for large media, proxy for paid APIs)"),
            ("P1.3", "Design data schema, relationships, indexes, API contracts, and migration strategy"),
            ("P1.4", "Plan authentication, session storage, and ownership/RLS rules before coding"),
        )
        p3_items = (
            ("P3.1", "Enable DB RLS on all user tables (`auth.uid() = user_id`, no `USING (true)` on private data, test with 2 accounts) & private storage buckets"),
            ("P3.2", "Keep `service_role`/`sb_secret_` and private keys out of `NEXT_PUBLIC_`/`VITE_`/`PUBLIC_` client env vars"),
            ("P3.3", "Verify payments, pricing, and webhook signatures strictly server-side with idempotency/atomic updates; enforce anti-IDOR & server validation"),
            ("P3.4", "Set security headers (CSP, HSTS, X-Frame-Options, nosniff), rate limiting on auth, and disable DEBUG in prod"),
            ("P3.5", "Verify new packages (anti-slopsquatting) and pass `agy-looper audit` (0 CRITICAL/HIGH) before deploy"),
        )
        p4_items = (
            ("P4.1", "Set up app shell, design tokens, DB schema, and auth baseline"),
            ("P4.2", "Build MVP features as vertical slices (DB -> API -> UI -> test) via briefs"),
            ("P4.3", "Implement loading, empty, success, and actionable error states per flow"),
        )
        p5_items = (
            ("P5.1", "Add unit/integration tests for core business logic and critical API routes"),
            ("P5.2", "Smoke-test end-to-end happy paths + unauthorized/invalid input cases"),
            ("P5.3", "Check mobile/desktop responsiveness, WCAG AA contrast, and keyboard navigation"),
            ("P5.4", "Confirm production build passes with zero type/lint errors"),
        )
        p6_items = (
            ("P6.1", "Configure production env vars, secure cookies/HTTPS, and DB migrations"),
            ("P6.2", "Set up CI check, health check endpoint, structured logs, and error tracking"),
            ("P6.3", "Confirm DB backup plan and fast rollback path before first deploy"),
        )

    phase_2 = RoadmapPhase(
        2,
        "Prep & Environment Hygiene",
        "Make the workspace safe, reproducible, and token-lean.",
        (
            ("P2.1", "Initialize Git with clean `.gitignore`, `.geminiignore`, and `.antigravityignore`"),
            ("P2.2", "Create `.env.example` documenting required vars without real secrets"),
            ("P2.3", "Verify formatter, linter/typecheck, and deterministic test command run locally"),
            ("P2.4", "Keep `GEMINI.md`/`CLAUDE.md` static; log progress only in `.bridge/exchange/STATE.md`"),
        ),
    )

    phase_7 = RoadmapPhase(
        7,
        "Launch, Docs & Handover",
        "Document enough that future-you (or another dev) can run and iterate.",
        (
            ("P7.1", "Update `README.md` with setup, env vars, run, test, and deploy commands"),
            ("P7.2", "Run post-launch smoke test on the live URL / installed binary / pipeline"),
            ("P7.3", "Record known limitations and v1.1 backlog items in `STATE.md` or issues"),
        ),
    )

    return (
        phase_0,
        RoadmapPhase(1, "Architecture & Contracts", "Lock boundaries, schemas, and contracts before coding.", p1_items),
        phase_2,
        RoadmapPhase(3, "Security & Privacy Baseline", "Close common high-impact flaws before building out.", p3_items),
        RoadmapPhase(4, "Vertical-Slice Build", "Deliver end-to-end slices via `EXECUTION_BRIEF.md` -> `verify`.", p4_items),
        RoadmapPhase(5, "QA, Edge Cases & UX Polish", "Verify behavior beyond the happy path.", p5_items),
        RoadmapPhase(6, "Deployment & Operability", "Ship safely with observability and rollback ready.", p6_items),
        phase_7,
    )


def render_roadmap(profile: str) -> str:
    """Render a compact, parseable ROADMAP.md for the chosen profile."""
    if profile not in PROFILES:
        valid = ", ".join(PROFILES.keys())
        raise ValueError(f"Unknown profile '{profile}'. Choose from: {valid}")

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    lines = [
        f"# PROJECT_ROADMAP ({profile})",
        "",
        f"> Profile: {PROFILES[profile]} | Created: {today}",
        "> Token rule: Read ONLY the current active phase (first phase with `[ ]`). Do not load the whole roadmap on every turn.",
        "",
    ]

    for phase in _build_phases(profile):
        lines.append(f"## Phase {phase.index}: {phase.title}")
        lines.append(f"_{phase.goal}_")
        for item_id, label in phase.items:
            lines.append(f"- [ ] [{item_id}] {label}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


_PHASE_HEADER_RE = re.compile(r"^## (Phase \d+: .+)$")
_CHECK_ITEM_RE = re.compile(r"^- \[([ xX])\] \[([A-Za-z0-9.\-]+)\] (.+)$")


def parse_roadmap(text: str) -> list[dict]:
    """Parse phases and checklist items from ROADMAP.md text."""
    phases: list[dict] = []
    current: dict | None = None

    for line in text.splitlines():
        m_phase = _PHASE_HEADER_RE.match(line.strip())
        if m_phase:
            current = {"title": m_phase.group(1), "goal": "", "items": []}
            phases.append(current)
            continue
        if current is None:
            continue
        stripped = line.strip()
        if stripped.startswith("_") and stripped.endswith("_") and not current["goal"]:
            current["goal"] = stripped.strip("_")
            continue
        m_item = _CHECK_ITEM_RE.match(stripped)
        if m_item:
            current["items"].append(
                {
                    "done": m_item.group(1).lower() == "x",
                    "id": m_item.group(2),
                    "text": m_item.group(3),
                }
            )
    return phases


def format_status(text: str) -> str:
    """Format a compact progress summary across all phases."""
    phases = parse_roadmap(text)
    if not phases:
        return "(ROADMAP.md has no recognizable checklist items)"

    total_items = sum(len(p["items"]) for p in phases)
    total_done = sum(1 for p in phases for item in p["items"] if item["done"])
    pct = int(round((total_done / total_items) * 100)) if total_items else 0

    lines = [f"Roadmap progress: {total_done}/{total_items} ({pct}%)"]
    active_title: str | None = None
    for phase in phases:
        p_total = len(phase["items"])
        p_done = sum(1 for item in phase["items"] if item["done"])
        if p_done == p_total and p_total > 0:
            tag = "[DONE]"
        elif active_title is None:
            tag = "[ACTIVE]"
            active_title = phase["title"]
        else:
            tag = "[NEXT]"
        lines.append(f"- {tag} {phase['title']}: {p_done}/{p_total}")
    return "\n".join(lines)


def format_active_phase(text: str) -> str:
    """Return markdown snippet containing ONLY the first incomplete phase (progressive disclosure)."""
    phases = parse_roadmap(text)
    if not phases:
        return ""
    for phase in phases:
        if any(not item["done"] for item in phase["items"]):
            lines = [f"### {phase['title']}"]
            if phase["goal"]:
                lines.append(f"_{phase['goal']}_")
            for item in phase["items"]:
                mark = "x" if item["done"] else " "
                lines.append(f"- [{mark}] [{item['id']}] {item['text']}")
            return "\n".join(lines)
    return "All roadmap phases completed."


def toggle_item(text: str, item_id: str, done: bool) -> tuple[str, bool]:
    """Toggle a checklist item by ID (case-insensitive). Returns (new_text, matched)."""
    target_id = item_id.strip().lower()
    new_mark = "x" if done else " "
    matched = False
    out_lines: list[str] = []

    for line in text.splitlines():
        m = _CHECK_ITEM_RE.match(line.strip())
        if m and m.group(2).lower() == target_id:
            out_lines.append(f"- [{new_mark}] [{m.group(2)}] {m.group(3)}")
            matched = True
        else:
            out_lines.append(line)

    return ("\n".join(out_lines).rstrip() + "\n"), matched
