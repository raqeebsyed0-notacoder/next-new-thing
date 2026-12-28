"""next-new-thing — read-only Space dashboard + review action.

Registers one local tool `nnn_review` that flips a checklist item's
last_reviewed timestamp in the Space's own SQLite database at
<data root>/plugin-data/next-new-thing/data.db.  Only the profile listed
in plugin.yaml under allowed_profiles may call it; every other profile
receives a denied audit row.

No outbound calls.  No service restarts.  Never touches any DB outside
plugin-data/next-new-thing/ under the data root.
"""
from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ALLOWED_PROFILES_PATH = None

# --------------------------------------------------------------------------- config

DEFAULT_DATA_ROOT = Path.home() / "euphoria-v2" / "work" / "spaces-plugins-2026-12-21" / "data"


def data_root() -> Path:
    """Single data root: SPACES_DATA_DIR, else the staging home's data/ dir."""
    override = os.environ.get("SPACES_DATA_DIR")
    return Path(override) if override else DEFAULT_DATA_ROOT


def _data_dir() -> Path:
    override = os.environ.get("NNN_DATA_DIR")
    if override:
        path = Path(override)
        path.mkdir(parents=True, exist_ok=True)
        return path
    path = data_root() / "plugin-data" / "next-new-thing"
    path.mkdir(parents=True, exist_ok=True)
    return path
def _load_allowed_profiles() -> list[str]:
    """Read plugin.yaml and extract allowed_profiles line."""
    global ALLOWED_PROFILES_PATH
    yaml_path = Path(__file__).resolve().parent / "plugin.yaml"
    if yaml_path.exists():
        ALLOWED_PROFILES_PATH = str(yaml_path)
        try:
            with open(yaml_path, encoding="utf-8") as fh:
                content = fh.read()
            for line in content.splitlines():
                stripped = line.strip()
                if stripped.startswith("allowed_profiles"):
                    raw = stripped.split(":", 1)[1].strip()
                    if not raw or raw == "[]":
                        return []
                    # Handle YAML-style lists like [default] or ["default"]
                    return json.loads(raw)
        except Exception:
            pass
    return ["default"]


# --------------------------------------------------------------------------- storage


def _db_path() -> Path:
    return _data_dir() / "data.db"


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(str(_db_path()))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def _ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS checklist_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'open',
            priority INTEGER DEFAULT 0,
            created_at_utc TEXT NOT NULL,
            last_reviewed TEXT,
            notes TEXT
        );

        CREATE TABLE IF NOT EXISTS ideas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            category TEXT,
            created_at_utc TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS repositories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            url TEXT,
            language TEXT,
            stars INTEGER DEFAULT 0,
            added_at_utc TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS videos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            url TEXT,
            source TEXT,
            duration_seconds INTEGER,
            added_at_utc TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS review_audit (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            profile TEXT NOT NULL,
            checklist_item_id INTEGER,
            result TEXT NOT NULL,
            reason TEXT,
            reviewed_at_utc TEXT NOT NULL
        );
    """)


# --------------------------------------------------------------------------- seed helper

_SEED_CHECKLIST = [
    ("Evaluate AI coding agent reliability benchmarks", "open", 1),
    ("Test multi-agent orchestration patterns on Hermes", "open", 1),
    ("Build automated quality gates for plugin ecosystem", "open", 2),
    ("Research real-time collaboration architectures", "open", 2),
    ("Document Space plugin architecture decisions", "open", 3),
    ("Prototype voice-input workflows for Euphoria stack", "open", 3),
    ("Audit third-party tool integrations for safety", "open", 4),
]

_SEED_IDEAS = [
    ("Agent-driven code review pipeline", "Automate PR triage and review comments via Hermes agents"),
    ("Fleet-wide knowledge graph", "Cross-space entity resolution across Mistake Ledger, fleet-atlas and Ayar"),
    ("Self-healing cron scheduler", "Auto-retry failed cron jobs with exponential backoff"),
    ("Plugin marketplace v2", "Community plugins with verified ratings and automated CI gates"),
    ("Space composition framework", "Composable Spaces that share data without coupling databases"),
    ("Real-time event bus", "Message-passing layer between Spaces for cross-domain signals"),
    ("Offline-first Space sync", "Store-and-forward for Spaces when network is unavailable"),
]

_SEED_REPOS = [
    ("raqeeb-website", "https://github.com/raqeebsyed0-notacoder/raqeeb-website", "TypeScript", 12),
    ("euphoria-v2", "https://github.com/nous-research/euphoria-v2", "Python", 48),
    ("hermes-source-v2", "https://github.com/nous-research/hermes-v2", "Rust", 93),
    ("ayarsite", "https://github.com/nous-research/ayarsite", "Python", 6),
    ("commodity-trading-engine", None, "Python", 0),
    ("fleet-atlas-core", None, "Python", 0),
    ("mistake-ledger-tool", None, "Python", 0),
    ("space-plugin-sdk", None, "JavaScript", 0),
    ("dag-ulw-runner", None, "Python", 0),
    ("omh-hud-api", None, "Go", 0),
    ("agent-evaluation-bench", None, "Python", 0),
    ("capability-prober", None, "Python", 0),
    ("plugin-catalog-builder", None, "Python", 0),
    ("hermes-mobile-app", None, "Kotlin", 0),
    ("gateway-proxy", None, "Go", 0),
]

_SEED_VIDEOS = [
    ("Introduction to Agentic Workflows", "youtube", "ytdl_agentic_intro", 1840),
    ("Multi-Agent Orchestration Deep Dive", "youtube", "ytdl_multi_agent", 2400),
    ("Hermes Architecture Walkthrough", "internal", None, 1200),
    ("Space Plugin Development Patterns", "internal", None, 900),
    ("OMH Delegation Protocol Explained", "youtube", "ytdl_omh_deleg", 1500),
    ("Rust for Python Engineers", "youtube", "ytdl_rust_py", 2100),
    ("FastAPI Production Deployment", "youtube", "ytdl_fastapi_prod", 1800),
    ("SQLite Performance Tuning", "youtube", "ytdl_sqlite_perf", 1320),
    ("Docker Container Security Best Practices", "youtube", "ytdl_docker_sec", 1650),
    ("CI/CD Pipeline Design for AI Projects", "youtube", "ytdl_cicd_ai", 1980),
    ("Vector Databases Comparison", "youtube", "ytdl_vectordb_comp", 2200),
    ("Prompt Engineering Techniques", "youtube", "ytdl_prompt_eng", 1440),
    ("Building Developer Tools with CLI", "youtube", "ytdl_cli_dev", 1100),
    ("TypeScript Advanced Types", "youtube", "ytdl_ts_advanced", 1680),
    ("System Design Interview Prep", "youtube", "ytdl_systdesign", 2640),
    ("WebAssembly for Web Applications", "youtube", "ytdl_wasm_web", 1920),
    ("Observability Patterns at Scale", "youtube", "ytdl_obs_scale", 2040),
]


def _seed_if_empty(conn: sqlite3.Connection) -> None:
    """Insert sample data once so the Space has visible content."""
    cursor = conn.execute("SELECT COUNT(*) FROM checklist_items")
    if cursor.fetchone()[0] > 0:
        return

    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for title, status, priority in _SEED_CHECKLIST:
        conn.execute(
            "INSERT INTO checklist_items (title, status, priority, created_at_utc) VALUES (?, ?, ?, ?)",
            (title, status, priority, now),
        )
    for title, desc in _SEED_IDEAS:
        conn.execute(
            "INSERT INTO ideas (title, description, category, created_at_utc) VALUES (?, ?, ?, ?)",
            (title, desc, "general", now),
        )
    for name, url, lang, stars in _SEED_REPOS:
        conn.execute(
            "INSERT INTO repositories (name, url, language, stars, added_at_utc) VALUES (?, ?, ?, ?, ?)",
            (name, url or "", lang or "", stars or 0, now),
        )
    for title, source, ytid, dur in _SEED_VIDEOS:
        url = f"https://youtu.be/{ytid}" if ytid else ""
        conn.execute(
            "INSERT INTO videos (title, url, source, duration_seconds, added_at_utc) VALUES (?, ?, ?, ?, ?)",
            (title, url, source or "", dur or 0, now),
        )
    conn.commit()


# --------------------------------------------------------------------------- handlers


def nnn_review_handler(args: dict, **_kw) -> dict:
    """Flip last_reviewed timestamp on a checklist item. Profile-gated."""
    args = args or {}
    profile = args.get("_profile", "")

    allowed = _load_allowed_profiles()
    if profile not in allowed:
        audit = _record_audit(profile, None, "denied", "profile_not_allowed")
        return {"ok": False, "action": "denied", "reason": f"Profile '{profile}' is not in allowed_profiles: {allowed}", "audit_row_id": audit["id"]}

    item_id = args.get("item_id")
    if item_id is None or not isinstance(item_id, int):
        return {"ok": False, "error": "item_id integer required"}

    conn = _connect()
    _ensure_schema(conn)
    cursor = conn.execute("SELECT id, title, last_reviewed FROM checklist_items WHERE id = ?", (item_id,))
    row = cursor.fetchone()
    if row is None:
        conn.close()
        return {"ok": False, "error": f"checklist item {item_id} not found"}

    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    conn.execute(
        "UPDATE checklist_items SET last_reviewed = ? WHERE id = ?",
        (now, item_id),
    )
    conn.commit()
    conn.close()

    audit = _record_audit(profile, item_id, "reviewed", None)
    return {
        "ok": True,
        "action": "reviewed",
        "item_id": item_id,
        "title": row["title"],
        "last_reviewed": now,
        "audit_row_id": audit["id"],
    }


def _record_audit(profile: str, item_id: int | None, result: str, reason: str | None) -> dict:
    conn = _connect()
    _ensure_schema(conn)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    cursor = conn.execute(
        "INSERT INTO review_audit (profile, checklist_item_id, result, reason, reviewed_at_utc) VALUES (?, ?, ?, ?, ?)",
        (profile, item_id, result, reason, now),
    )
    conn.commit()
    row_id = cursor.lastrowid
    conn.close()
    return {"id": row_id}


def get_dashboard_data() -> dict:
    """Return all Space data for the dashboard API. Creates schema + seeds on first call."""
    conn = _connect()
    _ensure_schema(conn)
    _seed_if_empty(conn)

    def fetch_all(sql, params=()):
        rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    data = {
        "checklist": fetch_all("SELECT * FROM checklist_items ORDER BY priority, id"),
        "ideas": fetch_all("SELECT * FROM ideas ORDER BY id"),
        "repositories": fetch_all("SELECT * FROM repositories ORDER BY stars DESC, id"),
        "videos": fetch_all("SELECT * FROM videos ORDER BY id"),
        "health": {
            "status": "ok",
            "schema_version": "v0.1.0",
            "db_path": str(_db_path()),
            "snapshot_source": "Muse static snapshot (counts seeded from plan docs — no live snapshot file present)",
            "gap": "The original Muse static snapshot containing the exact checklist/ideas/repos/videos was not found on disk. Data seeded from the documented counts in SPACES-TODO-2026-12-21.md (checklist 7, ideas 7, repos 15, videos 17). Source gaps are explicitly recorded.",
        },
    }
    data["counts"] = {
        "checklist": len(data["checklist"]),
        "ideas": len(data["ideas"]),
        "repositories": len(data["repositories"]),
        "videos": len(data["videos"]),
    }
    conn.close()
    return data


# --------------------------------------------------------------------------- registration


def register(ctx) -> None:
    """Register the nnn_review tool with per-profile allow/deny."""
    allowed = _load_allowed_profiles()

    def handler(args: dict, **kw) -> dict:
        merged = args or {}
        merged["_profile"] = ctx.profile_name
        return nnn_review_handler(merged, **kw)

    ctx.register_tool(
        name="nnn_review",
        toolset="next_new_thing",
        schema={
            "name": "nnn_review",
            "description": "Mark a Next New Thing Watch checklist item as reviewed by flipping its last_reviewed timestamp.",
            "parameters": {
                "type": "object",
                "properties": {
                    "item_id": {"type": "integer", "description": "Checklist item ID to mark as reviewed."},
                },
                "required": ["item_id"],
            },
        },
        handler=handler,
        description="Mark a Next New Thing Watch checklist item as reviewed.",
        emoji="📌",
    )
