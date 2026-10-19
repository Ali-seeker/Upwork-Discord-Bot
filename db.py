"""
db.py — SQLite database module for multi-platform freelancing job alerts.

Each platform has its own dedicated table in the database (e.g. upwork_jobs, guru_jobs, etc.).
Uses Python's built-in sqlite3.

Schema Design:
──────────────
• job_id (TEXT) — Platform's unique job ID.
• url_source (TEXT) — Search query or URL the job was found under.
• title (TEXT NOT NULL) — Job title.
• description (TEXT) — Full job description.
• budget (TEXT) — Budget or rate string.
• skills (TEXT) — Comma-separated skill names.
• posted_time (TEXT) — When the job was posted (ISO 8601 or raw string).
• fetched_at (TIMESTAMP) — When we scraped it (UTC).
• content_hash (TEXT) — sha256 hash of title|description|budget to detect updates.
• PRIMARY KEY (job_id, url_source)
"""

import os
import re
import sqlite3
from datetime import datetime, timezone, timedelta
from logger import get_logger

logger = get_logger(__name__)

# Database file lives in the project root
DB_PATH = os.path.join(os.path.dirname(__file__), "jobs.db")


def _get_connection() -> sqlite3.Connection:
    """
    Create a thread-safe connection to the SQLite database.
    Configures WAL (Write-Ahead Logging) and a 30s busy timeout for non-blocking
    concurrent reads/writes across 30+ freelance platforms.
    """
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    return conn


def get_platform_table(platform: str = "upwork") -> str:
    """Sanitizes platform name and returns the table name (e.g., 'upwork_jobs')."""
    clean = re.sub(r"[^a-zA-Z0-9_]", "", platform.strip().lower())
    return f"{clean}_jobs" if clean else "upwork_jobs"


def verify_database_integrity() -> bool:
    """
    Checks database integrity and checkpoints WAL log upon boot.
    Safely recovers from any abrupt laptop shutdowns or power losses.
    """
    try:
        conn = _get_connection()
        try:
            cur = conn.execute("PRAGMA quick_check;")
            res = cur.fetchone()[0]
            if res != "ok":
                logger.warning(f"🗄️ Database quick_check returned: {res}")
            conn.execute("PRAGMA wal_checkpoint(PASSIVE);")
            return True
        finally:
            conn.close()
    except Exception as e:
        logger.error(f"🗄️ Database integrity verification warning: {e}")
        return False


def init_db(platform: str = "upwork") -> None:
    """
    Initializes the database table for a specific platform.
    Also handles backward-compatible migration from legacy 'jobs' table to 'upwork_jobs'.
    """
    verify_database_integrity()
    table_name = get_platform_table(platform)
    conn = _get_connection()
    try:

        # Create platform table if it doesn't exist
        conn.execute(f"""
            CREATE TABLE IF NOT EXISTS [{table_name}] (
                job_id       TEXT,
                url_source   TEXT,
                title        TEXT NOT NULL,
                description  TEXT,
                budget       TEXT,
                skills       TEXT,
                posted_time  TEXT,
                fetched_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                content_hash TEXT DEFAULT '',
                PRIMARY KEY (job_id, url_source)
            )
        """)

        # Check existing columns in the table (for column migrations)
        cursor = conn.execute(f"PRAGMA table_info([{table_name}])")
        columns = [row["name"] for row in cursor.fetchall()]
        if columns and "content_hash" not in columns:
            try:
                conn.execute(f"ALTER TABLE [{table_name}] ADD COLUMN content_hash TEXT DEFAULT ''")
                logger.info(f"Added content_hash column to {table_name}.")
            except Exception as e:
                logger.error(f"Migration error for {table_name} content_hash: {e}")

        # Migration from legacy 'jobs' table to 'upwork_jobs'
        if platform.lower() == "upwork":
            cur = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='jobs'")
            has_legacy_jobs = cur.fetchone() is not None
            if has_legacy_jobs:
                # Migrate records from legacy 'jobs' to 'upwork_jobs'
                try:
                    conn.execute("""
                        INSERT OR IGNORE INTO upwork_jobs (job_id, url_source, title, description, budget, skills, posted_time, fetched_at, content_hash)
                        SELECT job_id, url_source, title, description, budget, skills, posted_time, fetched_at, 
                               COALESCE(content_hash, '')
                        FROM jobs
                    """)
                    logger.info("📦 Migrated existing records from legacy 'jobs' table to 'upwork_jobs'.")
                except Exception as e:
                    logger.warning(f"Note during legacy migration: {e}")

        conn.commit()
    finally:
        conn.close()


def save_job(job_dict: dict, url_source: str, content_hash: str = "", platform: str = "upwork") -> bool:
    """
    Insert or replace a job into the platform's database table.
    """
    table_name = get_platform_table(platform)
    conn = _get_connection()
    try:
        skills_val = job_dict.get("skills", "")
        if isinstance(skills_val, list):
            skills_val = ", ".join(str(s) for s in skills_val)
        elif isinstance(skills_val, dict):
            skills_val = str(skills_val)
        else:
            skills_val = str(skills_val or "")

        # Enforce single record per job_id across different search queries
        j_id = str(job_dict.get("job_id", "")).strip()
        if j_id:
            conn.execute(
                f"DELETE FROM [{table_name}] WHERE job_id = ? AND url_source != ?",
                (j_id, str(url_source or "")),
            )

        conn.execute(
            f"""
            INSERT OR REPLACE INTO [{table_name}] (
                job_id, url_source, title, description, budget, skills, posted_time, fetched_at, content_hash
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(job_dict.get("job_id", "")),
                str(url_source or ""),
                str(job_dict.get("title", "Untitled")),
                str(job_dict.get("description", "")),
                str(job_dict.get("budget", "")),
                skills_val,
                str(job_dict.get("posted_time", "")),
                datetime.now(timezone.utc).isoformat(),
                str(content_hash or ""),
            ),
        )
        conn.commit()
        return True
    finally:
        conn.close()


def is_job_duplicate(job_id: str = "", content_hash: str = "", platform: str = "upwork") -> bool:
    """
    Multi-level deduplication check across the platform table:
    1. Checks if content_hash already exists anywhere in the platform table (exact identical job content).
    2. Checks if job_id exists AND its stored content_hash equals content_hash (job already posted and unchanged).
    Returns True if either check matches an existing unchanged record.
    If job_id exists but content_hash has changed (job updated by client), returns False so it can be handled as an update.
    """
    table_name = get_platform_table(platform)
    conn = _get_connection()
    try:
        c_hash = str(content_hash).strip() if content_hash is not None else ""
        if c_hash:
            row = conn.execute(
                f"SELECT 1 FROM [{table_name}] WHERE content_hash = ? LIMIT 1",
                (c_hash,),
            ).fetchone()
            if row:
                return True

        j_id = str(job_id).strip() if job_id is not None else ""
        if j_id:
            row = conn.execute(
                f"SELECT content_hash FROM [{table_name}] WHERE job_id = ? LIMIT 1",
                (j_id,),
            ).fetchone()
            if row:
                stored = row["content_hash"] or ""
                # If stored hash matches current hash or no hash provided, it's an unchanged duplicate
                if stored == c_hash or not c_hash:
                    return True

        return False
    finally:
        conn.close()


def job_exists(job_id: str, url_source: str = "", platform: str = "upwork") -> bool:
    """
    Check if a job with this ID already exists anywhere in the platform table.
    """
    table_name = get_platform_table(platform)
    conn = _get_connection()
    try:
        j_id = str(job_id).strip() if job_id is not None else ""
        if j_id:
            row = conn.execute(
                f"SELECT 1 FROM [{table_name}] WHERE job_id = ? LIMIT 1",
                (j_id,),
            ).fetchone()
            return row is not None

        u_source = str(url_source).strip() if url_source is not None else ""
        if u_source and "search" not in u_source.lower() and "?" not in u_source:
            row = conn.execute(
                f"SELECT 1 FROM [{table_name}] WHERE url_source = ? LIMIT 1",
                (u_source,),
            ).fetchone()
            return row is not None

        return False
    finally:
        conn.close()


def get_job_hash(job_id: str, url_source: str = "", platform: str = "upwork") -> str | None:
    """
    Returns the content_hash of the job if it exists anywhere in the platform table,
    preventing duplicate alerts across different search queries.
    If the job does not exist in the table, returns None.
    NEVER falls back to url_source when job_id is provided, because url_source
    is often a shared search query URL across hundreds of different jobs.
    """
    table_name = get_platform_table(platform)
    conn = _get_connection()
    try:
        j_id = str(job_id).strip() if job_id is not None else ""
        if j_id:
            row = conn.execute(
                f"SELECT content_hash FROM [{table_name}] WHERE job_id = ? ORDER BY fetched_at DESC LIMIT 1",
                (j_id,),
            ).fetchone()
            if row:
                return row["content_hash"] if row["content_hash"] is not None else ""
            return None  # CRITICAL: If job_id is specified and not found, this is a BRAND NEW job!

        u_source = str(url_source).strip() if url_source is not None else ""
        if u_source:
            # Only use url_source if job_id was NOT provided AND url_source is not a generic search query
            if "search" not in u_source.lower() and "query" not in u_source.lower() and "?" not in u_source:
                row = conn.execute(
                    f"SELECT content_hash FROM [{table_name}] WHERE url_source = ? ORDER BY fetched_at DESC LIMIT 1",
                    (u_source,),
                ).fetchone()
                if row:
                    return row["content_hash"] if row["content_hash"] is not None else ""

        return None
    finally:
        conn.close()


def get_job_count(platform: str = "upwork") -> int:
    """Return the total number of jobs stored for a given platform."""
    table_name = get_platform_table(platform)
    conn = _get_connection()
    try:
        row = conn.execute(f"SELECT COUNT(*) as cnt FROM [{table_name}]").fetchone()
        return row["cnt"] if row else 0
    except sqlite3.OperationalError:
        return 0
    finally:
        conn.close()


def cleanup_old_jobs(days: int = 14, platform: str = "upwork") -> int:
    """
    Remove jobs from the platform's table that were fetched more than `days` ago.
    Returns the number of rows deleted.
    """
    table_name = get_platform_table(platform)
    conn = _get_connection()
    try:
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        cursor = conn.execute(f"DELETE FROM [{table_name}] WHERE fetched_at < ?", (cutoff,))
        conn.commit()
        deleted = cursor.rowcount
        if deleted > 0:
            logger.info(f"Cleaned up {deleted} jobs older than {days} days from {table_name}.")
        return deleted
    finally:
        conn.close()


def deduplicate_platform_table(platform: str) -> int:
    """
    Removes duplicate entries from a platform table, keeping the earliest record per job_id.
    """
    table_name = get_platform_table(platform)
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(f"""
            DELETE FROM [{table_name}]
            WHERE rowid NOT IN (
                SELECT MIN(rowid)
                FROM [{table_name}]
                GROUP BY job_id
            )
        """)
        deleted = cur.rowcount
        conn.commit()
        if deleted > 0:
            logger.info(f"[DB] Cleaned up {deleted} duplicate records from [{table_name}].")
        return deleted
    finally:
        conn.close()


def get_all_job_counts() -> dict[str, int]:
    """Return a dictionary of job counts across all platform tables."""
    conn = _get_connection()
    try:
        cursor = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%_jobs'"
        )
        tables = [row["name"] for row in cursor.fetchall()]
        counts = {}
        for tbl in tables:
            platform = tbl[:-5]  # strip '_jobs'
            row = conn.execute(f"SELECT COUNT(*) as cnt FROM [{tbl}]").fetchone()
            counts[platform] = row["cnt"] if row else 0
        return counts
    finally:
        conn.close()


def init_all_platform_dbs(platforms: list[str] | None = None) -> None:
    """Initializes tables for a list of platforms (defaults to ['upwork'])."""
    if platforms is None:
        platforms = ["upwork"]
    for p in platforms:
        init_db(p)
