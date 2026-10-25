"""
upwork/seo_sync.py — Helper module to sync new Upwork jobs from Discord Bot to Upwork SEO Bot.

How it works:
1. Filters jobs for "python" or "automation" (in title, description, skills, or search label).
2. Inserts new unique jobs directly into Upwork-SEO-Bot's local SQLite database (upwork_jobs.db).
3. The SEO Bot automatically evaluates viable jobs via ChatGPT and publishes SEO blogs to Google Sheets.
"""

import os
import sqlite3
from datetime import datetime, timezone
from logger import get_logger

logger = get_logger(__name__)


def get_seo_db_path() -> str:
    """Resolve the path to upwork_jobs.db for Upwork-Seo-Bot."""
    env_path = os.getenv("SEO_BOT_DB_PATH")
    if env_path:
        return env_path

    # Candidate paths for Upwork-Seo-Bot
    candidates = [
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "Upwork-Seo-Bot", "upwork_jobs.db")),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "Upwork-Seo-Bot", "upwork_jobs.db")),
        r"E:\Upwork-Seo-Bot\upwork_jobs.db",
        os.path.abspath(os.path.join(os.path.expanduser("~"), "Desktop", "Upwork-Seo-Bot", "upwork_jobs.db")),
        os.path.join(os.getcwd(), "upwork_jobs.db"),
    ]

    for c in candidates:
        if os.path.exists(c):
            return c
        parent = os.path.dirname(c)
        if os.path.exists(parent):
            return c

    return candidates[0]


def _safe_print(text: str):
    try:
        print(text)
    except UnicodeEncodeError:
        print(text.encode("ascii", errors="replace").decode("ascii"))


def sync_to_seo_bot(job_dict: dict, label: str = "") -> bool:
    """
    Sync a newly fetched, deduplicated job to the SEO Bot if it is Python or Automation.

    Args:
        job_dict: Dictionary containing job data (job_id, title, description, budget, skills, posted_time, content_hash)
        label: The keyword/search label under which the job was found (e.g. 'Python', 'React', 'automation')

    Returns:
        True if synced to SEO Bot DB, False if skipped or failed.
    """
    if not job_dict:
        return False

    title = str(job_dict.get("title", "")).lower()
    desc = str(job_dict.get("description", "")).lower()
    skills = str(job_dict.get("skills", "")).lower()
    label_lower = str(label or "").lower()

    # Sirf Python aur Automation filter karein
    is_target = any(
        k in title or k in desc or k in skills or k in label_lower
        for k in ["python", "automation"]
    )
    if not is_target:
        return False

    db_path = get_seo_db_path()

    try:
        conn = sqlite3.connect(db_path, timeout=10.0)
        conn.execute("PRAGMA journal_mode=WAL")
        cur = conn.cursor()

        # Ensure table exists in case of fresh DB
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                job_id       TEXT,
                url_source   TEXT,
                title        TEXT NOT NULL,
                description  TEXT,
                budget       TEXT,
                skills       TEXT,
                posted_time  TEXT,
                fetched_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                content_hash TEXT DEFAULT '',
                evaluated    INTEGER DEFAULT 0,
                decision     TEXT DEFAULT '',
                evaluated_at TIMESTAMP,
                PRIMARY KEY (job_id, url_source)
            )
            """
        )

        cur.execute(
            """
            INSERT OR IGNORE INTO jobs (
                job_id, url_source, title, description, budget, skills,
                posted_time, fetched_at, content_hash, evaluated, decision
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, '')
            """,
            (
                job_dict.get("job_id"),
                label or "automation",
                job_dict.get("title", ""),
                job_dict.get("description", ""),
                job_dict.get("budget", ""),
                job_dict.get("skills", ""),
                job_dict.get("posted_time", ""),
                datetime.now(timezone.utc).isoformat(),
                job_dict.get("content_hash", ""),
            ),
        )
        conn.commit()
        conn.close()
        job_title = job_dict.get("title", "")[:50]
        _safe_print(f"✨ [SEO Bot Synced]: {job_title}")
        logger.info(f"[UPWORK] ✨ [SEO Bot Synced]: {job_title}")
        return True
    except Exception as e:
        _safe_print(f"⚠️ [SEO Sync Error]: {e}")
        logger.warning(f"[UPWORK] ⚠️ [SEO Sync Error]: {e}")
        return False
