/* gemini-agy-looper interactive landing page (vanilla JS, zero dependencies) */

const SAWERIA_URL = "https://saweria.co/adamfadhlurahman";

const ONE_PROMPT_INSTALL =
  'Install https://github.com/adamfadhlurahman/gemini-agy-looper.git globally (use pipx or uv if available, otherwise run pip install --no-deps git+https://github.com/adamfadhlurahman/gemini-agy-looper.git or clone into ~/.tools/gemini-agy-looper, never inside this project folder) and initialize it in this project.';

const HERO_WORDS = ["scan repo.", "loop error.", "baca ulang.", "tebak diff."];

const TRANSPORT_DATA = {
  folder: {
    geminiName: "Gemini Task",
    geminiMeta: "Attach .bridge/exchange/",
    seam: "exchange/",
    steps: [
      {
        dir: "to-right",
        active: "ide",
        file: "pack-context --skeleton -> .bridge/exchange/PROJECT_CONTEXT.md",
        desc: "AGY menulis ringkasan struktur repo, skeleton 16 bahasa, dan fase aktif roadmap ke folder exchange/ yang sudah diredaksi.",
      },
      {
        dir: "to-left",
        active: "gemini",
        file: "Gemini Task -> .bridge/exchange/EXECUTION_BRIEF.md",
        desc: "Gemini membaca konteks langsung dari folder terisolasi lalu menulis brief (< 1.500 token) langsung ke disk. pull-brief mendeteksinya lewat SHA-256.",
      },
      {
        dir: "to-right",
        active: "ide",
        file: "verify (exit 2) -> .bridge/exchange/ERROR_PACKET.md",
        desc: "Jika gagal 2 kali beruntun, verify membaca log UTF-8/UTF-16 di internal/last_run.log lalu menulis paket error ter-redaksi untuk didiagnosis Gemini.",
      },
      {
        dir: "to-right",
        active: "gemini",
        file: "pack-state --review -> .bridge/exchange/REVIEW_PACKET.md",
        desc: "Setelah test hijau, AGY menawarkan revisi kecil di tempat atau mengirim ringkasan diff & skeleton ke Gemini Mode 3 untuk review menyeluruh.",
      },
    ],
  },
  clipboard: {
    geminiName: "Gemini Web",
    geminiMeta: "gemini.google.com / Gem",
    seam: "Ctrl+V",
    steps: [
      {
        dir: "to-right",
        active: "ide",
        file: "pack-context --skeleton -> Clipboard (<= 8.000 chars)",
        desc: "AGY menyalin struktur repo, STATE.md, dan skeleton kode bebas secret ke clipboard. Cukup tekan Ctrl+V bersama @agy-architect di Gemini.",
      },
      {
        dir: "to-left",
        active: "gemini",
        file: "Blok 4-backtick -> pull-brief -> EXECUTION_BRIEF.md",
        desc: "Gemini membalas satu blok copyable yang aman untuk nested code fence. pull-brief membongkar pagar markdown otomatis dan menyimpan snapshot rollback.",
      },
      {
        dir: "to-right",
        active: "ide",
        file: "verify (exit 2) -> Clipboard ERROR_PACKET.md",
        desc: "Rem 2-Strike menyalin log error 60 baris terakhir, diff, dan kode traceback ter-redaksi ke clipboard agar Gemini membuat FIX_BLUEPRINT.md.",
      },
      {
        dir: "to-right",
        active: "gemini",
        file: "pack-state --review -> Clipboard BRIDGE_REVIEW_PACKET",
        desc: "Tekan Ctrl+V di Gemini Web untuk konsultasi atau revisi fitur berikutnya, atau gunakan pack-state saat ingin membuka sesi chat baru yang bersih.",
      },
    ],
  },
};

const BOUNDARY_MODES = {
  exchange: {
    exposed: [
      { name: "PROJECT_CONTEXT.md", status: "Ter-redaksi", cls: "is-exposed" },
      { name: "STATE.md", status: "Ter-redaksi", cls: "is-exposed" },
      { name: "ROADMAP.md", status: "Checklist SDLC", cls: "is-exposed" },
      { name: "ERROR_PACKET.md", status: "Ter-redaksi", cls: "is-exposed" },
      { name: "REVIEW_PACKET.md", status: "Ter-redaksi", cls: "is-exposed" },
      { name: "EXECUTION_BRIEF.md / FIX_BLUEPRINT.md", status: "Tulis brief", cls: "is-exposed" },
    ],
    blocked: [
      { name: ".env, .env.*, *.pem, *.key, credentials*", status: "Di luar folder", cls: "is-blocked" },
      { name: "*.csv, *.xlsx, *.pdf, *.db, *.sqlite*", status: "Di luar folder", cls: "is-blocked" },
      { name: ".bridge/internal/last_run.log", status: "Di luar folder", cls: "is-blocked" },
      { name: ".bridge/internal/snapshots/latest/", status: "Di luar folder", cls: "is-blocked" },
      { name: ".bridge/internal/*.json & .bridge/run.py", status: "Di luar folder", cls: "is-blocked" },
      { name: "Seluruh kode sumber pribadi", status: "Di luar folder", cls: "is-blocked" },
    ],
    verdict:
      "Direkomendasikan: isolasi penuh level sistem operasi. Gemini tidak bisa mengakses secret, data lokal, maupun log mentah meski prompt diabaikan.",
  },
  bridge: {
    exposed: [
      { name: "exchange/*.md", status: "Ter-redaksi", cls: "is-exposed" },
      { name: "internal/last_run.log", status: "Log mentah!", cls: "is-danger" },
      { name: "internal/snapshots/latest/", status: "Salinan mentah!", cls: "is-danger" },
      { name: "internal/strikes.json, metrics.json", status: "File internal", cls: "is-danger" },
    ],
    blocked: [
      { name: ".env, *.pem, *.key, credentials*", status: "Di luar folder", cls: "is-blocked" },
      { name: "*.csv, *.xlsx, *.pdf, *.db, *.sqlite*", status: "Di luar folder", cls: "is-blocked" },
      { name: "Kode sumber lain di luar snapshot", status: "Di luar folder", cls: "is-blocked" },
    ],
    verdict:
      "Kurang aman: layout .bridge/ induk memuat folder internal/. Pindahkan attach Folder di Gemini Task ke .bridge/exchange/ saja.",
  },
  root: {
    exposed: [
      { name: "Semua file kode proyek", status: "Terbaca", cls: "is-exposed" },
      { name: ".bridge/exchange/*.md", status: "Ter-redaksi", cls: "is-exposed" },
      { name: ".env, *.csv, *.db (hanya dijaga .geminiignore)", status: "Andalkan aturan", cls: "is-danger" },
      { name: ".bridge/internal/* (hanya dijaga .geminiignore)", status: "Andalkan aturan", cls: "is-danger" },
    ],
    blocked: [
      { name: "File yang ditolak .geminiignore (best-effort)", status: "Bukan sandbox OS", cls: "is-blocked" },
    ],
    verdict:
      "Cocok hanya untuk eksperimen tanpa secret atau data pribadi. Jika ada API key, database lokal, atau file klien, gunakan .bridge/exchange/.",
  },
};

const REDACTOR_PRESETS = {
  secret: // agy-audit: ignore (intentional demo text for interactive redactor playground)
    'MIDTRANS_SERVER_KEY=SB-Mid-server-1234567890abcdef\nGITHUB_TOKEN=ghp_A1b2C3d4E5f6G7h8I9j0K1L2\nAuthorization: Bearer supersecrettokenvalue123456\nDATABASE_URL=postgres://admin:s3cr3tp4ss@db.internal.id/prod\nOPENAI_KEY=sk-proj-AbCdEfGhIjKlMnOpQrStUvWxYz123456', // agy-audit: ignore
  pii:
    'File "C:\\Users\\adamf\\projects\\app.py", line 42\nTraceback: /home/budi/repo/server.py:19\nUser email: budi.santoso@company.co.id\nPhone: +62 812-3456-7890 or 081399998888\nNIK: 3201123456789012 | Card: 4111-1111-1111-1111',
  guard:
    'Placeholder email: test@example.com\nSystem path: C:\\Users\\Public\\shared.txt\nSafe token: <your_api_key>\nUnix ms timestamp: 1797860198621\nVersion: 1.2.3 on port 8080\nReal leak: sari@startup.id | 081234567890',
};

const ROADMAP_PROFILES = {
  "web-fullstack": [
    {
      title: "Phase 0: Discovery & Scope",
      goal: "Kunci masalah utama dan fitur MVP sebelum menulis kode.",
      items: [
        ["P0.1", "Tentukan masalah utama, target user, dan metrik sukses"],
        ["P0.2", "Pisahkan fitur MVP dari ide lanjutan"],
        ["P0.3", "Catat batasan biaya, hosting, dan tenggat"],
        ["P0.4", "Tulis acceptance criteria alur utama"],
      ],
    },
    {
      title: "Phase 1: Architecture & Contracts",
      goal: "Kunci stack, skema data, API, dan strategi auth.",
      items: [
        ["P1.1", "Pilih stack minimal (framework, API, DB) dan struktur folder"],
        ["P1.2", "Rancang model data, relasi, index, dan migrasi"],
        ["P1.3", "Definisikan kontrak API, format error, dan state klien"],
        ["P1.4", "Rencanakan autentikasi, session, dan hak akses"],
      ],
    },
    {
      title: "Phase 2: Prep & Environment Hygiene",
      goal: "Jaga repo aman, konsisten, dan hemat token.",
      items: [
        ["P2.1", "Inisialisasi Git, .gitignore, .geminiignore, dan .antigravityignore"],
        ["P2.2", "Buat .env.example tanpa secret asli"],
        ["P2.3", "Pastikan linter, typecheck, dan perintah test jalan lokal"],
        ["P2.4", "Biarkan GEMINI.md/CLAUDE.md statis; catat progres di STATE.md"],
      ],
    },
    {
      title: "Phase 3: Security & Privacy Baseline",
      goal: "Tutup celah berisiko tinggi sebelum fitur meluas.",
      items: [
        ["P3.1", "Validasi semua input pengguna di sisi server"],
        ["P3.2", "Terapkan cek kepemilikan/otorisasi di tiap route (anti-IDOR)"],
        ["P3.3", "Lindungi dari XSS, SQLi, CSRF; atur CORS dan rate limit"],
        ["P3.4", "Simpan secret hanya di server dan samarkan PII di log"],
      ],
    },
    {
      title: "Phase 4: Vertical-Slice Build",
      goal: "Bangun fitur per irisan utuh via EXECUTION_BRIEF.md -> verify.",
      items: [
        ["P4.1", "Siapkan shell aplikasi, design token, skema DB, dan auth dasar"],
        ["P4.2", "Bangun fitur MVP end-to-end (DB -> API -> UI -> test)"],
        ["P4.3", "Tambahkan state loading, empty, success, dan error"],
      ],
    },
    {
      title: "Phase 5: QA, Edge Cases & UX Polish",
      goal: "Uji di luar skenario ideal.",
      items: [
        ["P5.1", "Tulis unit dan integration test untuk logika & API kritis"],
        ["P5.2", "Uji akses ditolak (401/403) dan input invalid"],
        ["P5.3", "Cek responsif mobile, kontras WCAG AA, dan navigasi keyboard"],
      ],
    },
    {
      title: "Phase 6: Deployment & Operability",
      goal: "Rilis dengan pemantauan dan jalur rollback.",
      items: [
        ["P6.1", "Atur env produksi, cookie aman/HTTPS, dan migrasi DB"],
        ["P6.2", "Pasang CI check, endpoint health, dan pemantauan error"],
        ["P6.3", "Pastikan backup DB dan langkah rollback siap"],
      ],
    },
    {
      title: "Phase 7: Launch, Docs & Handover",
      goal: "Dokumentasi cukup agar mudah dirawat.",
      items: [
        ["P7.1", "Perbarui README (setup, env, run, test, deploy)"],
        ["P7.2", "Smoke test URL live setelah rilis"],
        ["P7.3", "Catat batasan dan backlog v1.1"],
      ],
    },
  ],
  "api-backend": [
    {
      title: "Phase 0: Discovery & Scope",
      goal: "Tentukan konsumen API dan kontrak utama.",
      items: [
        ["P0.1", "Identifikasi konsumen API, SLA dasar, dan kebutuhan utama"],
        ["P0.2", "Pisahkan endpoint MVP dari fase berikutnya"],
      ],
    },
    {
      title: "Phase 1: Architecture & Contracts",
      goal: "Rancang skema DB dan kontrak OpenAPI/endpoint.",
      items: [
        ["P1.1", "Pisahkan routes, service, dan repository secara bersih"],
        ["P1.2", "Rancang skema DB, index, dan strategi migrasi"],
        ["P1.3", "Dokumentasikan request/response, status code, dan error envelope"],
      ],
    },
    {
      title: "Phase 2: Prep & Environment Hygiene",
      goal: "Rapikan repositori dan konfigurasi tes.",
      items: [
        ["P2.1", "Git, .gitignore, .geminiignore, .antigravityignore, .env.example"],
        ["P2.2", "Linter, typecheck, dan perintah test deterministik"],
      ],
    },
    {
      title: "Phase 3: Security & Privacy Baseline",
      goal: "Amankan autentikasi, query, dan upload.",
      items: [
        ["P3.1", "Validasi payload ketat di server & query berparameter"],
        ["P3.2", "Enforce otorisasi objek (anti-IDOR), CORS, dan rate limit"],
        ["P3.3", "Hash password (Argon2/bcrypt) & redaksi PII di log"],
      ],
    },
    {
      title: "Phase 4: Vertical-Slice Build",
      goal: "Implementasi endpoint per domain dengan idempotency.",
      items: [
        ["P4.1", "Bangun skema DB, migrasi, dan data seed"],
        ["P4.2", "Bangun auth -> CRUD inti -> logika bisnis via brief"],
      ],
    },
    {
      title: "Phase 5: QA & Resilience",
      goal: "Verifikasi 401/403/404/422 dan paginasi.",
      items: [
        ["P5.1", "Integration test sukses & skenario gagal utama"],
        ["P5.2", "Cek batas paginasi dan jumlah query agar tetap cepat"],
      ],
    },
    {
      title: "Phase 6: Deployment & Operability",
      goal: "Siapkan /health, log terstruktur, dan rollback DB.",
      items: [
        ["P6.1", "Env produksi non-debug & CI test otomatis"],
        ["P6.2", "Endpoint /health, alert, backup, dan rencana rollback"],
      ],
    },
  ],
  "cli-script": [
    {
      title: "Phase 0: Discovery & Scope",
      goal: "Pastikan input, output, dan kasus pakai jelas.",
      items: [
        ["P0.1", "Tentukan input, output, dan pengguna utama skrip"],
        ["P0.2", "Tetapkan cakupan MVP tanpa fitur berlebih"],
      ],
    },
    {
      title: "Phase 1: Architecture & Flags",
      goal: "Utamakan stdlib dan kontrak exit code.",
      items: [
        ["P1.1", "Utamakan pustaka standar (zero deps bila memungkinkan)"],
        ["P1.2", "Definisikan flag CLI, format output, dan exit code"],
      ],
    },
    {
      title: "Phase 2: Prep & Environment Hygiene",
      goal: "Rapikan isolasi file dan perintah test.",
      items: [
        ["P2.1", "Git, file ignore, .env.example, dan runner test"],
      ],
    },
    {
      title: "Phase 3: Security & Safety",
      goal: "Cegah path traversal, injeksi perintah, dan kebocoran log.",
      items: [
        ["P3.1", "Validasi path & argumen CLI sebelum eksekusi"],
        ["P3.2", "Beri timeout pada semua subprocess atau request jaringan"],
        ["P3.3", "Jangan cetak token atau PII mentah ke stdout"],
      ],
    },
    {
      title: "Phase 4: Build & Edge Cases",
      goal: "Tangani file kosong, UTF-8/UTF-16, dan interupsi.",
      items: [
        ["P4.1", "Bangun modul inti yang mudah diuji"],
        ["P4.2", "Hubungkan parser CLI dengan pesan error yang jelas"],
      ],
    },
    {
      title: "Phase 5: Cross-Platform QA",
      goal: "Uji lintas OS dan fitur dry-run/rollback.",
      items: [
        ["P5.1", "Unit test happy path dan exit code error"],
        ["P5.2", "Uji path Windows/POSIX dan perilaku dry-run"],
      ],
    },
    {
      title: "Phase 6: Packaging & Docs",
      goal: "Instalasi bersih dan dokumentasi flag.",
      items: [
        ["P6.1", "Pin metadata paket & CI matrix OS"],
        ["P6.2", "Tulis contoh penggunaan singkat di README"],
      ],
    },
  ],
  "mobile-app": [
    {
      title: "Phase 0: Discovery & Scope",
      goal: "Fokus pada alur inti layar kecil.",
      items: [
        ["P0.1", "Tentukan platform target (Android/iOS) dan fitur MVP"],
        ["P0.2", "Tentukan apakah fitur offline dibutuhkan"],
      ],
    },
    {
      title: "Phase 1: Architecture & Navigation",
      goal: "Petakan navigasi dan kontrak API.",
      items: [
        ["P1.1", "Pilih framework (Flutter/RN/Expo) dan state management"],
        ["P1.2", "Definisikan grafik layar dan strategi cache lokal"],
      ],
    },
    {
      title: "Phase 2: Prep & Hygiene",
      goal: "Siapkan ignore file dan environment dev/staging.",
      items: [
        ["P2.1", "Git, file ignore, linter, dan perintah build lokal"],
      ],
    },
    {
      title: "Phase 3: Mobile Security & Privacy",
      goal: "Jangan simpan token polos atau key privat di bundle.",
      items: [
        ["P3.1", "Simpan token di Keychain/Keystore OS"],
        ["P3.2", "Proxy panggilan API sensitif lewat backend HTTPS"],
        ["P3.3", "Minta izin OS seminimal mungkin dengan alasan jelas"],
      ],
    },
    {
      title: "Phase 4: Build Core Flows",
      goal: "Shell navigasi, API, dan state offline/retry.",
      items: [
        ["P4.1", "Bangun navigasi dan token tema UI"],
        ["P4.2", "Tangani koneksi buruk, loading, empty, dan error UI"],
      ],
    },
    {
      title: "Phase 5: Device QA & A11y",
      goal: "Uji layar kecil/besar, safe area, dan keyboard.",
      items: [
        ["P5.1", "Uji overlap keyboard, safe area, dan ukuran sentuh >= 44pt"],
        ["P5.2", "Cek kontras warna dan label aksesibilitas"],
      ],
    },
    {
      title: "Phase 6: Release Build",
      goal: "Siapkan flavor rilis, crash report, dan pengungkapan privasi.",
      items: [
        ["P6.1", "Konfigurasi ikon, splash, versioning, dan release check"],
        ["P6.2", "Lengkapi kebijakan privasi & deskripsi izin store"],
      ],
    },
  ],
  "data-ai": [
    {
      title: "Phase 0: Discovery & Scope",
      goal: "Kunci pertanyaan analitik atau metrik evaluasi.",
      items: [
        ["P0.1", "Tentukan tujuan pipeline/model dan kriteria berhasil"],
        ["P0.2", "Klasifikasikan sumber data (apakah memuat PII?)"],
      ],
    },
    {
      title: "Phase 1: Data Contract & Budget",
      goal: "Tetapkan skema data dan batas biaya token/compute.",
      items: [
        ["P1.1", "Tulis skema input/output, tipe, aturan null, dan frekuensi"],
        ["P1.2", "Pilih baseline sederhana dan anggaran latensi/biaya"],
      ],
    },
    {
      title: "Phase 2: Prep & Hygiene",
      goal: "Pastikan dataset privat tidak masuk Git maupun prompt.",
      items: [
        ["P2.1", "Blokir .csv/.xlsx/.db/.parquet lewat .gitignore & .geminiignore"],
        ["P2.2", "Pin versi dependensi untuk reproduksibilitas"],
      ],
    },
    {
      title: "Phase 3: Privacy & Agent Guardrails",
      goal: "Cegah kebocoran data, prompt injection, dan loop biaya.",
      items: [
        ["P3.1", "Simpan kredensial di env var & redaksi log/trace"],
        ["P3.2", "Batasi iterasi tool/agent dan biaya token per eksekusi"],
      ],
    },
    {
      title: "Phase 4: Pipeline & Checkpointing",
      goal: "Fail loud saat skema rusak, simpan checkpoint rerun.",
      items: [
        ["P4.1", "Validasi skema otomatis saat ingest"],
        ["P4.2", "Tambahkan caching agar rerun tidak buang kuota"],
      ],
    },
    {
      title: "Phase 5: Data Quality & Evals",
      goal: "Bandingkan output dengan baseline dan kasus tepi.",
      items: [
        ["P5.1", "Assertion otomatis untuk null, duplikat, dan jumlah baris"],
        ["P5.2", "Jalankan eval set termasuk kasus adversarial"],
      ],
    },
    {
      title: "Phase 6: Monitoring & Docs",
      goal: "Deteksi schema drift dan catat cara rerun.",
      items: [
        ["P6.1", "Alert saat schema drift atau lonjakan biaya"],
        ["P6.2", "Dokumentasikan lineage, skor eval, dan langkah rollback"],
      ],
    },
  ],
  "landing-static": [
    {
      title: "Phase 0: Discovery & Scope",
      goal: "Kunci audiens, pesan utama, dan CTA sebelum desain.",
      items: [
        ["P0.1", "Tentukan audiens target dan satu aksi utama"],
        ["P0.2", "Daftar bagian halaman MVP tanpa section filler"],
      ],
    },
    {
      title: "Phase 1: Architecture & Assets",
      goal: "Stack statis ringan tanpa DB atau auth yang tidak perlu.",
      items: [
        ["P1.1", "Pilih stack ringan (HTML/CSS/JS, Astro, atau Vite)"],
        ["P1.2", "Siapkan copy nyata, media, dan breakpoint responsif"],
      ],
    },
    {
      title: "Phase 2: Prep & Environment",
      goal: "Repo rapi dengan preview lokal cepat.",
      items: [
        ["P2.1", "Git, file ignore, dan verifikasi preview/build lokal"],
      ],
    },
    {
      title: "Phase 3: Security & Privacy",
      goal: "Nol secret di bundle klien dan form tervalidasi.",
      items: [
        ["P3.1", "Pastikan tidak ada API key di kode frontend"],
        ["P3.2", "Audit skrip pihak ketiga dan header keamanan host"],
      ],
    },
    {
      title: "Phase 4: Vertical-Slice Build",
      goal: "Bangun shell dan section nyata per brief.",
      items: [
        ["P4.1", "Shell navigasi, token warna, dan tipografi"],
        ["P4.2", "Konten utama dan interaksi responsif"],
      ],
    },
    {
      title: "Phase 5: QA, Speed & A11y",
      goal: "Uji mobile, kontras, link, dan keyboard.",
      items: [
        ["P5.1", "Nol horizontal overflow di mobile & tablet"],
        ["P5.2", "Cek kontras WCAG AA, fokus keyboard, dan alt text"],
      ],
    },
    {
      title: "Phase 6: Deploy & Launch",
      goal: "HTTPS aktif, domain sesuai, README jelas.",
      items: [
        ["P6.1", "Deploy ke GitHub Pages / Cloudflare / Vercel"],
        ["P6.2", "Smoke test seluruh CTA dan tautan live"],
      ],
    },
  ],
};

const COMMANDS = [
  {
    name: "init",
    cat: "setup",
    catLabel: "Setup & Roadmap",
    desc: "Pasang profil agen (agy, claude, cursor, codex), buat .bridge/exchange/ & internal/, tulis shim run.py, dan isi 3 file ignore otomatis.",
    trigger: 'Ucapkan: "Initialize gemini-agy-looper in this project"',
  },
  {
    name: "pack-context",
    cat: "core",
    catLabel: "Siklus Inti",
    desc: "Kumpulkan pohon file, STATE.md, fase aktif ROADMAP.md, dan skeleton 16 bahasa (ter-redaksi) ke PROJECT_CONTEXT.md + clipboard.",
    trigger: 'Ucapkan: "Prepare project context for Gemini"',
  },
  {
    name: "pull-brief",
    cat: "core",
    catLabel: "Siklus Inti",
    desc: "Auto-deteksi Folder Mode (hash sync.json) atau bongkar blok 4-backtick clipboard ke EXECUTION_BRIEF.md + simpan snapshot rollback.",
    trigger: 'Ucapkan: "Execute brief"',
  },
  {
    name: "verify",
    cat: "core",
    catLabel: "Siklus Inti",
    desc: "Jalankan Verification Command, simpan log mentah di internal/last_run.log, cek drift target file, dan aktifkan 2-Strike Breaker (exit 2).",
    trigger: 'Dipanggil otomatis setelah "Execute brief" / "Apply fix"',
  },
  {
    name: "pack-error",
    cat: "safety",
    catLabel: "Keamanan & State",
    desc: "Baca log UTF-8/UTF-16 (60 baris), diff staged/unstaged, file untracked baru (lewati ignore), dan redaksi secret/OS path/PII ke ERROR_PACKET.md.",
    trigger: "Dipanggil otomatis oleh verify pada Strike ke-2",
  },
  {
    name: "pull-fix",
    cat: "core",
    catLabel: "Siklus Inti",
    desc: "Terima FIX_BLUEPRINT.md dari Folder Mode atau clipboard, buat snapshot rollback, lalu siap diterapkan ke file target.",
    trigger: 'Ucapkan: "Apply fix"',
  },
  {
    name: "pack-state",
    cat: "safety",
    catLabel: "Keamanan & State",
    desc: "Salin STATE.md + git status; dengan --review membuat REVIEW_PACKET.md berisi diff stat, ringkasan audit keamanan otomatis, dan skeleton berubah.",
    trigger: 'Ucapkan: "Siapkan review untuk Gemini"',
  },
  {
    name: "handoff",
    cat: "safety",
    catLabel: "Keamanan & State",
    desc: "Simpan/lanjutkan HANDOFF_LATEST.md ter-redaksi dalam 1 kalimat (otomatis mempertahankan keputusan terkunci, dead ends & non-goals dari Gemini Task; --fresh untuk reset).",
    trigger: 'Ucapkan di Gemini Task atau AGY: "Save handoff" / "Resume"',
  },
  {
    name: "audit",
    cat: "safety",
    catLabel: "Keamanan & State",
    desc: "Pemindai keamanan & reliabilitas statis stdlib (SEC-001..SEC-011: env drift, silent errors, localhost leak); --release tampilkan Scorecard GREEN/YELLOW/RED sebelum deploy.",
    trigger: 'Ucapkan: "Audit keamanan" / "Siap deploy?" / "Cek readiness"',
  },
  {
    name: "hook",
    cat: "safety",
    catLabel: "Keamanan & State",
    desc: "Pasang, cek status, atau hapus Git pre-commit hook non-destruktif yang menjalankan audit --staged tanpa merusak hook existing.",
    trigger: 'Ucapkan: "Pasang pre-commit hook"',
  },
  {
    name: "watch",
    cat: "bridge",
    catLabel: "Eksekusi & Loop",
    desc: "Pantau .bridge/exchange/ secara legal (SHA-256 + debounce). Default notify/auto-pull/copy; --exec agy jalankan agy -p sandboxed dengan rem --max-runs 3 (pilih stay watch atau geser manual).",
    trigger: 'Ucapkan: "Nyalakan mode watch" / "Geser manual"',
  },
  {
    name: "upgrade",
    cat: "setup",
    catLabel: "Setup & Roadmap",
    desc: "Perbarui skill/rule agen, .bridge/run.py, dan file ignore secara non-destruktif tanpa menimpa STATE.md, ROADMAP.md, atau DESIGN_TOKENS.md.",
    trigger: 'Ucapkan: "Upgrade looper di repo ini"',
  },
  {
    name: "checklist",
    cat: "setup",
    catLabel: "Setup & Roadmap",
    desc: "Buat, lihat progres, cetak fase aktif (--active), atau centang item di ROADMAP.md (15 profil: 6 coding + 9 non-coding dengan Role Split & AVAILABLE_TOOLS.md).",
    trigger: 'Ucapkan: "Create a research-academic roadmap" / "Mark P0.1 done"',
  },
  {
    name: "rollback",
    cat: "safety",
    catLabel: "Keamanan & State",
    desc: "Pulihkan file target dan STATE.md dari snapshot pra-eksekusi terakhir di internal/snapshots/latest/, bahkan tanpa Git.",
    trigger: 'Ucapkan: "Undo last brief" / "Rollback"',
  },
  {
    name: "stats",
    cat: "safety",
    catLabel: "Keamanan & State",
    desc: "Tampilkan metrik ROI lokal (brief, breaker, secret/PII diredaksi, estimasi turn dihemat) tanpa telemetri jaringan.",
    trigger: 'Ucapkan: "Show bridge stats"',
  },
  {
    name: "skill",
    cat: "setup",
    catLabel: "Setup & Roadmap",
    desc: "Salin atau cetak instruksi agy-architect SKILL.md (6 mode: Discovery, Plan, Debug, Formal Auditor, SDLC Builder + Watch/Brownfield, Handoff) ke clipboard untuk Gemini.",
    trigger: 'Ucapkan: "Copy Gemini skill to clipboard"',
  },
  {
    name: "doctor",
    cat: "setup",
    catLabel: "Setup & Roadmap",
    desc: "Audit kesiapan Python, clipboard, Git, layout .bridge/exchange/, file legacy, .gitignore/.geminiignore/.antigravityignore, dan file sensitif/data.",
    trigger: 'Ucapkan: "Check if gemini-agy-looper is ready"',
  },
];

const INSTALL_TABS = {
  prompt: {
    code: ONE_PROMPT_INSTALL,
    note: "Tempel satu kalimat ini di Antigravity, Claude Code, atau Cursor di dalam folder proyekmu.",
  },
  pipx: {
    code: "pipx install git+https://github.com/adamfadhlurahman/gemini-agy-looper.git\nagy-looper init --profile web-fullstack",
    note: "Pilihan global bersih bila pipx sudah terpasang.",
  },
  uv: {
    code: "uv tool install git+https://github.com/adamfadhlurahman/gemini-agy-looper.git\nagy-looper init --profile web-fullstack",
    note: "Instalasi global cepat memakai uv.",
  },
  clone: {
    code: "git clone https://github.com/adamfadhlurahman/gemini-agy-looper.git ~/.tools/gemini-agy-looper\npython ~/.tools/gemini-agy-looper/scripts/bridge.py init --target /path/to/your-project",
    note: "Clone selalu di luar folder proyek. Shim .bridge/run.py dibuat otomatis.",
  },
  upgrade: {
    code: "uv tool install --force git+https://github.com/adamfadhlurahman/gemini-agy-looper.git\nagy-looper init",
    note: "Memigrasikan layout flat .bridge/* lama ke exchange/ + internal/ dan membuat .antigravityignore.",
  },
};

/* Helpers */
async function copyText(text) {
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
      return true;
    }
  } catch {
    // Fall through to legacy textarea copy
  }
  const ta = document.createElement("textarea");
  ta.value = text;
  ta.setAttribute("readonly", "");
  ta.style.position = "fixed";
  ta.style.left = "-9999px";
  document.body.appendChild(ta);
  ta.select();
  let ok = false;
  try {
    ok = document.execCommand("copy");
  } catch {
    ok = false;
  }
  ta.remove();
  return ok;
}

function showStatus(el, msg) {
  if (!el) return;
  el.textContent = msg;
  window.clearTimeout(el._timer);
  el._timer = window.setTimeout(() => {
    el.textContent = "";
  }, 3500);
}

/* Motion Preference & Manual Toggle (R-39) */
const osReduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
let motionPaused = osReduced;
const motionToggle = document.getElementById("motionToggle");
const motionToggleLabel = document.getElementById("motionToggleLabel");
const mobileMotionToggle = document.getElementById("mobileMotionToggle");

function syncMotionUI() {
  document.body.classList.toggle("reduce-motion", motionPaused);
  if (motionToggle) {
    motionToggle.setAttribute("aria-pressed", String(motionPaused));
  }
  if (motionToggleLabel) {
    motionToggleLabel.textContent = motionPaused ? "Lanjut gerak" : "Jeda gerak";
  }
  if (mobileMotionToggle) {
    mobileMotionToggle.setAttribute("aria-pressed", String(motionPaused));
    mobileMotionToggle.textContent = motionPaused ? "Lanjutkan animasi halaman" : "Jeda animasi halaman";
  }
}

function toggleMotion() {
  motionPaused = !motionPaused;
  syncMotionUI();
}

motionToggle?.addEventListener("click", toggleMotion);
mobileMotionToggle?.addEventListener("click", toggleMotion);
syncMotionUI();

/* Mobile Drawer (R-03, R-26, R-32) */
const menuBtn = document.getElementById("menuBtn");
const mobileDrawer = document.getElementById("mobileDrawer");

function setMenuOpen(open) {
  if (!menuBtn || !mobileDrawer) return;
  menuBtn.setAttribute("aria-expanded", String(open));
  menuBtn.textContent = open ? "Tutup" : "Menu";
  mobileDrawer.hidden = !open;
  document.body.style.overflow = open ? "hidden" : "";
}

menuBtn?.addEventListener("click", () => {
  const isOpen = menuBtn.getAttribute("aria-expanded") === "true";
  setMenuOpen(!isOpen);
});

mobileDrawer?.querySelectorAll("a").forEach((link) => {
  link.addEventListener("click", () => setMenuOpen(false));
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && mobileDrawer && !mobileDrawer.hidden) {
    setMenuOpen(false);
    menuBtn?.focus();
  }
});

/* Scroll progress rail & active workflow aside spy */
const scrollRailBar = document.getElementById("scrollRailBar");
let rafPending = false;
function updateScrollRail() {
  rafPending = false;
  if (!scrollRailBar) return;
  const max = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
  const ratio = Math.min(1, Math.max(0, window.scrollY / max));
  scrollRailBar.style.transform = `scaleX(${ratio.toFixed(4)})`;
}

window.addEventListener(
  "scroll",
  () => {
    if (!rafPending) {
      rafPending = true;
      window.requestAnimationFrame(updateScrollRail);
    }
  },
  { passive: true }
);
updateScrollRail();

/* Reveal observer */
const revealEls = document.querySelectorAll(".reveal");
if ("IntersectionObserver" in window && !osReduced) {
  const revealObs = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          revealObs.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.12, rootMargin: "0px 0px -30px 0px" }
  );
  revealEls.forEach((el) => revealObs.observe(el));
} else {
  revealEls.forEach((el) => el.classList.add("is-visible"));
}

/* Hero kinetic word swap (stops cleanly when motionPaused) */
const heroSwap = document.getElementById("heroSwap");
let heroWordIdx = 0;
window.setInterval(() => {
  if (motionPaused || !heroSwap || document.hidden) return;
  heroSwap.classList.add("is-leaving");
  window.setTimeout(() => {
    heroWordIdx = (heroWordIdx + 1) % HERO_WORDS.length;
    heroSwap.textContent = HERO_WORDS[heroWordIdx];
    heroSwap.classList.remove("is-leaving");
    heroSwap.classList.add("is-entering");
    window.requestAnimationFrame(() => {
      window.requestAnimationFrame(() => {
        heroSwap.classList.remove("is-entering");
      });
    });
  }, 240);
}, 2800);

/* Hero copy install CTA */
const heroCopyBtn = document.getElementById("heroCopyInstall");
const heroCopyStatus = document.getElementById("heroCopyStatus");
heroCopyBtn?.addEventListener("click", async () => {
  const ok = await copyText(ONE_PROMPT_INSTALL);
  showStatus(
    heroCopyStatus,
    ok ? "Prompt instalasi tersalin ke clipboard." : "Clipboard diblokir; gunakan tab Opsi Instalasi di bawah."
  );
});

/* Hero Dual-Transport Interactive Stage */
let curMode = "folder";
let curStep = 0;
const modeBtns = document.querySelectorAll("[data-mode]");
const stepBtns = document.querySelectorAll("[data-step]");
const stageStepLabel = document.getElementById("stageStepLabel");
const geminiNodeName = document.getElementById("geminiNodeName");
const geminiNodeMeta = document.getElementById("geminiNodeMeta");
const seamLabel = document.getElementById("seamLabel");
const flowPacket = document.getElementById("flowPacket");
const nodeIde = document.getElementById("nodeIde");
const nodeGemini = document.getElementById("nodeGemini");
const stageFile = document.getElementById("stageFile");
const stageDesc = document.getElementById("stageDesc");

function renderTransportStage() {
  const data = TRANSPORT_DATA[curMode];
  const step = data.steps[curStep];
  modeBtns.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.mode === curMode)));
  stepBtns.forEach((b) => b.setAttribute("aria-pressed", String(Number(b.dataset.step) === curStep)));
  if (stageStepLabel) stageStepLabel.textContent = `Langkah ${curStep + 1} / 4`;
  if (geminiNodeName) geminiNodeName.textContent = data.geminiName;
  if (geminiNodeMeta) geminiNodeMeta.textContent = data.geminiMeta;
  if (seamLabel) seamLabel.textContent = data.seam;
  if (stageFile) stageFile.textContent = step.file;
  if (stageDesc) stageDesc.textContent = step.desc;
  if (flowPacket) {
    flowPacket.classList.toggle("to-right", step.dir === "to-right");
    flowPacket.classList.toggle("to-left", step.dir === "to-left");
  }
  nodeIde?.classList.toggle("is-active", step.active === "ide");
  nodeGemini?.classList.toggle("is-active", step.active === "gemini");
}

modeBtns.forEach((btn) => {
  btn.addEventListener("click", () => {
    curMode = btn.dataset.mode;
    renderTransportStage();
  });
});

stepBtns.forEach((btn) => {
  btn.addEventListener("click", () => {
    curStep = Number(btn.dataset.step);
    renderTransportStage();
  });
});
renderTransportStage();

/* Workflow sticky index jump + scroll spy */
const jumpBtns = document.querySelectorAll("[data-jump]");
jumpBtns.forEach((btn) => {
  btn.addEventListener("click", () => {
    const target = document.getElementById(btn.dataset.jump);
    target?.scrollIntoView({ behavior: motionPaused ? "auto" : "smooth", block: "start" });
  });
});

const wfArticles = document.querySelectorAll(".wf-step");
if ("IntersectionObserver" in window && wfArticles.length) {
  const spy = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          const id = entry.target.id;
          jumpBtns.forEach((b) => b.classList.toggle("is-current", b.dataset.jump === id));
        }
      });
    },
    { rootMargin: "-30% 0px -55% 0px", threshold: 0.05 }
  );
  wfArticles.forEach((el) => spy.observe(el));
}

/* Interactive 2-Strike Simulator */
let strikes = 0;
const pip1 = document.getElementById("pip1");
const pip2 = document.getElementById("pip2");
const strikeCountText = document.getElementById("strikeCountText");
const strikeSimOut = document.getElementById("strikeSimOut");

function updateStrikeUI(message) {
  pip1?.classList.toggle("is-hit", strikes >= 1);
  pip2?.classList.toggle("is-hit", strikes >= 2);
  if (strikeCountText) strikeCountText.textContent = `${strikes}/2`;
  if (strikeSimOut) strikeSimOut.textContent = message;
}

document.getElementById("simFailBtn")?.addEventListener("click", () => {
  if (strikes >= 2) {
    updateStrikeUI(
      "[STOP] Sudah di Strike 2/2. Jangan lanjut mengedit file! Buka Gemini untuk membuat FIX_BLUEPRINT.md dari .bridge/exchange/ERROR_PACKET.md, lalu jalankan pull-fix."
    );
    return;
  }
  strikes += 1;
  if (strikes === 1) {
    updateStrikeUI(
      "[FAIL] Strike 1/2: pytest gagal (exit 1).\nLog disimpan ke .bridge/internal/last_run.log.\nAgen boleh mencoba perbaikan 1 kali lagi."
    );
  } else {
    updateStrikeUI(
      "[STOP] 2-STRIKE CIRCUIT BREAKER AKTIF (exit 2).\n- Menulis .bridge/exchange/ERROR_PACKET.md (ter-redaksi secret, path OS & PII)\n- Menyalin paket ke clipboard untuk Gemini Web\n- Hentikan edit! Katakan 'Apply fix' setelah menerima FIX_BLUEPRINT.md."
    );
  }
});

document.getElementById("simPassBtn")?.addEventListener("click", () => {
  strikes = 0;
  updateStrikeUI(
    "[PASS] Verifikasi lulus. Counter strike direset ke 0/2.\nLangkah berikutnya: perbarui .bridge/exchange/STATE.md, lalu pilih revisi kecil di AGY atau 'siapkan review untuk Gemini'."
  );
});

document.getElementById("simResetBtn")?.addEventListener("click", () => {
  strikes = 0;
  updateStrikeUI(
    'Status: siap. Klik "Simulasikan Test Gagal" untuk melihat bagaimana circuit breaker menghentikan loop tebak-tebakan.'
  );
});

/* Security Boundary Explorer */
const attachBtns = document.querySelectorAll("[data-attach]");
const exposedList = document.getElementById("exposedList");
const blockedList = document.getElementById("blockedList");
const boundaryVerdict = document.getElementById("boundaryVerdict");

function renderBoundary(mode) {
  const data = BOUNDARY_MODES[mode];
  attachBtns.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.attach === mode)));

  const fill = (listEl, items) => {
    if (!listEl) return;
    listEl.innerHTML = "";
    items.forEach((item) => {
      const li = document.createElement("li");
      li.className = `boundary-item ${item.cls}`;
      const name = document.createElement("span");
      name.textContent = item.name;
      const status = document.createElement("span");
      status.className = "boundary-status";
      status.textContent = item.status;
      li.append(name, status);
      listEl.appendChild(li);
    });
  };

  fill(exposedList, data.exposed);
  fill(blockedList, data.blocked);
  if (boundaryVerdict) boundaryVerdict.textContent = data.verdict;
}

attachBtns.forEach((btn) => {
  btn.addEventListener("click", () => renderBoundary(btn.dataset.attach));
});
renderBoundary("exchange");

/* Client-Side Redaction Sandbox (mirrors gemini_agy_bridge/redactor.py rules) */
const redactorInput = document.getElementById("redactorInput");
const redactorOutput = document.getElementById("redactorOutput");
const redactorMeta = document.getElementById("redactorMeta");

const PLACEHOLDERS = new Set(["...", "xxx", "changeme", "your_api_key", "your-api-key", "redacted", "[redacted]", "none", "null", "true", "false"]);
const SAFE_WIN = new Set(["public", "default", "default user", "all users", "<user>", "redacted"]);
const SAFE_POSIX = new Set(["shared", "linuxbrew", "<user>", "redacted"]);
const SAFE_DOMAINS = ["@example.com", "@example.org", "@example.net", "@test.local", "@localhost", "@users.noreply.github.com"];

function runRedactor(raw) {
  if (!raw) return { text: "", count: 0 };
  let count = 0;
  let out = raw;

  const replaceCount = (regex, replacement) => {
    out = out.replace(regex, (...args) => {
      count += 1;
      return typeof replacement === "function" ? replacement(...args) : replacement;
    });
  };

  replaceCount(/-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----/g, "[REDACTED:PRIVATE_KEY]");
  replaceCount(/\bAIza[0-9A-Za-z\-_]{35}\b/g, "[REDACTED:GOOGLE_API_KEY]");
  replaceCount(/\b(?:gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,})\b/g, "[REDACTED:GITHUB_TOKEN]");
  replaceCount(/\bsk-(?:proj-|ant-|live-|test-)?[A-Za-z0-9\-_]{20,}\b/g, "[REDACTED:API_KEY]");
  replaceCount(/\b(?:AKIA|ASIA)[0-9A-Z]{16}\b/g, "[REDACTED:AWS_KEY]");
  replaceCount(/(\bAuthorization\s*[:=]\s*(?:Bearer|Basic)\s+)([^\s"'`]+)/gi, (_, p1) => `${p1}[REDACTED]`);
  replaceCount(/\b(Bearer\s+)[A-Za-z0-9\-._~+/]{16,}=*/g, (_, p1) => `${p1}[REDACTED]`);

  out = out.replace(/([a-zA-Z][a-zA-Z0-9+.-]*:\/\/[^:\s/@]+:)([^@\s/]+)(@)/g, (m, p1, pass, p3) => {
    if (PLACEHOLDERS.has(pass.toLowerCase()) || pass.startsWith("<")) return m;
    count += 1;
    return `${p1}[REDACTED]${p3}`;
  });

  out = out.replace(/^([ \t]*(?:export\s+)?[A-Z0-9_]*(?:API_KEY|SERVER_KEY|ACCESS_KEY|SIGNING_KEY|ENCRYPTION_KEY|SECRET|TOKEN|PASSWORD|PASSWD|PRIVATE_KEY|CLIENT_SECRET|AUTH_KEY)[A-Z0-9_]*\s*[:=]\s*)(['"]?)([^\s'"#]+)\2/gim, (m, p1, quote, val) => {
    if (PLACEHOLDERS.has(val.toLowerCase()) || val.startsWith("<") || val.startsWith("${") || val.startsWith("$") || val.includes("[REDACTED")) return m;
    count += 1;
    return `${p1}${quote}[REDACTED]${quote}`;
  });

  const maskUser = (safeSet) => (m, prefix, user) => {
    if (safeSet.has(user.toLowerCase()) || user.startsWith("<")) return m;
    count += 1;
    return `${prefix}<USER>`;
  };
  out = out.replace(/([A-Za-z]:\\Users\\)([^\\/\s"':<>|*?\r\n]+)/gi, maskUser(SAFE_WIN));
  out = out.replace(/([A-Za-z]:\/Users\/)([^\\/\s"':<>|*?\r\n]+)/gi, maskUser(SAFE_WIN));
  out = out.replace(/(?<![A-Za-z0-9])(\/(?:Users|home)\/)([^\\/\s"':<>|*?\r\n]+)/g, maskUser(SAFE_POSIX));

  out = out.replace(/\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b/g, (addr) => {
    const low = addr.toLowerCase();
    if (SAFE_DOMAINS.some((d) => low.endsWith(d))) return addr;
    count += 1;
    return "[REDACTED:EMAIL]";
  });

  replaceCount(/(?<!\w)(?:(?:\+62|62)[\s\-]?8[1-9][0-9]{1,3}[\s\-]?[0-9]{3,4}[\s\-]?[0-9]{2,5}|08[1-9][0-9]{1,3}[\s\-]?[0-9]{3,4}[\s\-]?[0-9]{2,5})(?!\w)/g, "[REDACTED:PHONE]");
  replaceCount(/(?<!\w)\+[1-9][0-9]{0,2}[\s\-](?:\([0-9]{2,4}\)[\s\-]?|[0-9]{2,4}[\s\-])[0-9]{3,4}[\s\-][0-9]{3,4}(?!\w)/g, "[REDACTED:PHONE]");
  replaceCount(/(?<![A-Za-z0-9_\-.])\d{4}[\s\-]\d{4}[\s\-]\d{4}[\s\-]\d{4}(?![A-Za-z0-9_\-.])/g, "[REDACTED:ID]");

  out = out.replace(/(?<![A-Za-z0-9_\-.])(\d{13,19})(?![A-Za-z0-9_\-.])/g, (m, digits) => {
    if (digits.length === 13) {
      const n = Number(digits);
      if (n >= 1500000000000 && n <= 2100000000000) return digits;
    }
    count += 1;
    return "[REDACTED:ID]";
  });

  return { text: out, count };
}

function updateRedactorView() {
  if (!redactorInput || !redactorOutput || !redactorMeta) return;
  const raw = redactorInput.value;
  if (!raw.trim()) {
    redactorOutput.textContent = "(Ketik teks atau pilih salah satu contoh di atas untuk melihat hasil redaksi.)";
    redactorMeta.textContent = "0 pola terdeteksi.";
    return;
  }
  const res = runRedactor(raw);
  redactorOutput.textContent = res.text;
  redactorMeta.textContent = `${res.count} pola sensitif / path OS / PII berhasil disamarkan secara lokal.`;
}

document.querySelectorAll("[data-preset]").forEach((btn) => {
  btn.addEventListener("click", () => {
    if (!redactorInput) return;
    redactorInput.value = REDACTOR_PRESETS[btn.dataset.preset] || "";
    updateRedactorView();
  });
});

redactorInput?.addEventListener("input", updateRedactorView);
if (redactorInput) {
  redactorInput.value = REDACTOR_PRESETS.pii;
  updateRedactorView();
}

/* Interactive SDLC Roadmap Builder (6 profiles + progressive disclosure) */
let curProfile = "web-fullstack";
const checkedState = {};
const profileTabs = document.querySelectorAll("[data-profile]");
const roadmapPhases = document.getElementById("roadmapPhases");
const roadmapProgressText = document.getElementById("roadmapProgressText");
const roadmapProgressBar = document.getElementById("roadmapProgressBar");
const roadmapBarFill = document.getElementById("roadmapBarFill");
const activePhaseSnippet = document.getElementById("activePhaseSnippet");

function getProfileCheckedSet(profile) {
  if (!checkedState[profile]) checkedState[profile] = new Set();
  return checkedState[profile];
}

function renderRoadmap() {
  const phases = ROADMAP_PROFILES[curProfile];
  const doneSet = getProfileCheckedSet(curProfile);
  profileTabs.forEach((t) => t.setAttribute("aria-selected", String(t.dataset.profile === curProfile)));

  let total = 0;
  let done = 0;
  let activePhase = null;

  if (roadmapPhases) roadmapPhases.innerHTML = "";
  phases.forEach((phase) => {
    const pTotal = phase.items.length;
    const pDone = phase.items.filter(([id]) => doneSet.has(id)).length;
    total += pTotal;
    done += pDone;
    if (!activePhase && pDone < pTotal) activePhase = phase;

    if (!roadmapPhases) return;
    const group = document.createElement("div");
    group.className = "phase-group";
    const h4 = document.createElement("h4");
    const titleSpan = document.createElement("span");
    titleSpan.textContent = phase.title;
    const countSpan = document.createElement("span");
    countSpan.style.fontFamily = "var(--font-mono)";
    countSpan.style.fontSize = "0.82rem";
    countSpan.textContent = `${pDone}/${pTotal}`;
    h4.append(titleSpan, countSpan);
    group.appendChild(h4);

    const ul = document.createElement("ul");
    ul.className = "check-list";
    phase.items.forEach(([id, label]) => {
      const li = document.createElement("li");
      const lbl = document.createElement("label");
      lbl.className = `check-row ${doneSet.has(id) ? "is-done" : ""}`;
      const cb = document.createElement("input");
      cb.type = "checkbox";
      cb.checked = doneSet.has(id);
      cb.addEventListener("change", () => {
        if (cb.checked) doneSet.add(id);
        else doneSet.delete(id);
        renderRoadmap();
      });
      const txt = document.createElement("span");
      const code = document.createElement("code");
      code.textContent = id;
      txt.append(code, document.createTextNode(` ${label}`));
      lbl.append(cb, txt);
      li.appendChild(lbl);
      ul.appendChild(li);
    });
    group.appendChild(ul);
    roadmapPhases.appendChild(group);
  });

  const pct = total ? Math.round((done / total) * 100) : 0;
  if (roadmapProgressText) roadmapProgressText.textContent = `Progres (${curProfile}): ${done}/${total} (${pct}%)`;
  if (roadmapProgressBar) roadmapProgressBar.setAttribute("aria-valuenow", String(pct));
  if (roadmapBarFill) roadmapBarFill.style.width = `${pct}%`;

  if (activePhaseSnippet) {
    if (!activePhase) {
      activePhaseSnippet.textContent = `## Active Roadmap Phase (.bridge/exchange/ROADMAP.md)\nAll roadmap phases completed for ${curProfile}.`;
    } else {
      const lines = [
        "## Active Roadmap Phase (.bridge/exchange/ROADMAP.md)",
        `### ${activePhase.title}`,
        `_${activePhase.goal}_`,
        ...activePhase.items.map(([id, text]) => `- [${doneSet.has(id) ? "x" : " "}] [${id}] ${text}`),
      ];
      activePhaseSnippet.textContent = lines.join("\n");
    }
  }
}

profileTabs.forEach((tab) => {
  tab.addEventListener("click", () => {
    curProfile = tab.dataset.profile;
    renderRoadmap();
  });
});

document.getElementById("roadmapResetBtn")?.addEventListener("click", () => {
  getProfileCheckedSet(curProfile).clear();
  renderRoadmap();
});
renderRoadmap();

/* Searchable 12-Command Directory */
let cmdCat = "all";
const cmdSearch = document.getElementById("cmdSearch");
const cmdGrid = document.getElementById("cmdGrid");
const cmdEmpty = document.getElementById("cmdEmpty");
const cmdEmptyText = document.getElementById("cmdEmptyText");
const cmdCatBtns = document.querySelectorAll("[data-cat]");

function renderCommands() {
  const q = (cmdSearch?.value || "").trim().toLowerCase();
  const filtered = COMMANDS.filter((c) => {
    const catOk = cmdCat === "all" || c.cat === cmdCat;
    const textOk =
      !q ||
      c.name.toLowerCase().includes(q) ||
      c.desc.toLowerCase().includes(q) ||
      c.trigger.toLowerCase().includes(q);
    return catOk && textOk;
  });

  cmdCatBtns.forEach((b) => b.setAttribute("aria-selected", String(b.dataset.cat === cmdCat)));

  if (!cmdGrid || !cmdEmpty) return;
  cmdGrid.innerHTML = "";
  if (!filtered.length) {
    cmdEmpty.hidden = false;
    if (cmdEmptyText) {
      cmdEmptyText.textContent = q
        ? `Tidak ada perintah yang cocok dengan "${cmdSearch.value.trim()}".`
        : "Tidak ada perintah pada kategori ini.";
    }
    return;
  }

  cmdEmpty.hidden = true;
  filtered.forEach((c) => {
    const card = document.createElement("article");
    card.className = "cmd-row";
    const top = document.createElement("div");
    top.className = "cmd-row__top";
    const name = document.createElement("span");
    name.className = "cmd-name";
    name.textContent = `agy-looper ${c.name}`;
    const cat = document.createElement("span");
    cat.className = "cmd-cat";
    cat.textContent = c.catLabel;
    top.append(name, cat);
    const desc = document.createElement("p");
    desc.className = "cmd-desc";
    desc.textContent = c.desc;
    const trig = document.createElement("p");
    trig.className = "cmd-trigger";
    trig.textContent = c.trigger;
    card.append(top, desc, trig);
    cmdGrid.appendChild(card);
  });
}

cmdSearch?.addEventListener("input", renderCommands);
cmdCatBtns.forEach((b) => {
  b.addEventListener("click", () => {
    cmdCat = b.dataset.cat;
    renderCommands();
  });
});
document.getElementById("cmdClearBtn")?.addEventListener("click", () => {
  cmdCat = "all";
  if (cmdSearch) cmdSearch.value = "";
  renderCommands();
  cmdSearch?.focus();
});
renderCommands();

/* Install Tabs & Real Copy */
let curInstall = "prompt";
const installTabs = document.querySelectorAll("[data-install]");
const installCode = document.getElementById("installCode");
const installNote = document.getElementById("installNote");
const installCopyStatus = document.getElementById("installCopyStatus");

function renderInstall() {
  const item = INSTALL_TABS[curInstall];
  installTabs.forEach((b) => b.setAttribute("aria-selected", String(b.dataset.install === curInstall)));
  if (installCode) installCode.textContent = item.code;
  if (installNote) installNote.textContent = item.note;
}

installTabs.forEach((b) => {
  b.addEventListener("click", () => {
    curInstall = b.dataset.install;
    renderInstall();
  });
});

document.getElementById("copyInstallTabBtn")?.addEventListener("click", async () => {
  const ok = await copyText(INSTALL_TABS[curInstall].code);
  showStatus(installCopyStatus, ok ? "Perintah berhasil disalin." : "Gagal menyalin otomatis; pilih teks di atas lalu salin manual.");
});
renderInstall();

/* FAQ Accordion */
document.querySelectorAll(".faq-q").forEach((btn) => {
  btn.addEventListener("click", () => {
    const expanded = btn.getAttribute("aria-expanded") === "true";
    const panel = document.getElementById(btn.getAttribute("aria-controls"));
    btn.setAttribute("aria-expanded", String(!expanded));
    panel?.classList.toggle("is-open", !expanded);
  });
});

/* Saweria Support Section */
let curAmount = "Rp15.000";
const saweriaLink = document.getElementById("saweriaLink");
const saweriaPreview = document.getElementById("saweriaPreview");
const saweriaStatus = document.getElementById("saweriaStatus");
const saweriaPlaceholderNote = document.getElementById("saweriaPlaceholderNote");
const tierBtns = document.querySelectorAll("[data-amount]");

if (saweriaLink) saweriaLink.setAttribute("href", SAWERIA_URL);
if (saweriaPlaceholderNote) saweriaPlaceholderNote.hidden = true;

document.getElementById("copySaweriaUrl")?.addEventListener("click", async () => {
  const ok = await copyText(SAWERIA_URL);
  showStatus(
    saweriaStatus,
    ok ? "Link saweria.co/adamfadhlurahman tersalin." : "Gagal menyalin link otomatis."
  );
});

tierBtns.forEach((btn) => {
  btn.addEventListener("click", () => {
    curAmount = btn.dataset.amount;
    tierBtns.forEach((b) => b.setAttribute("aria-pressed", String(b === btn)));
    if (saweriaPreview) {
      const strong = document.createElement("strong");
      strong.textContent = curAmount;
      saweriaPreview.replaceChildren(
        document.createTextNode("Nominal pilihan: "),
        strong,
        document.createTextNode(". Pembayaran diproses langsung di halaman resmi Saweria.")
      );
    }
  });
});

document.getElementById("copySaweriaMsg")?.addEventListener("click", async () => {
  const msg = `Dukungan ${curAmount} untuk pengembangan gemini-agy-looper. Terima kasih sudah membuatnya gratis dan bebas dependensi!`;
  const ok = await copyText(msg);
  showStatus(saweriaStatus, ok ? "Pesan dukungan tersalin; tempel saat mengirim di Saweria." : "Gagal menyalin pesan otomatis.");
});
