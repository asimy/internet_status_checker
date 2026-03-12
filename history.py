"""SQLite-backed history storage for check results."""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path


class HistoryDB:
    """Stores check results and site baselines in SQLite."""

    def __init__(self, db_path: Path | str | None = None):
        if db_path is None:
            db_path = self._default_path()
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.row_factory = sqlite3.Row
        self._create_tables()

    @staticmethod
    def _default_path() -> Path:
        return Path.home() / ".local" / "share" / "internet_status_checker" / "history.db"

    def _create_tables(self) -> None:
        self._conn.executescript("""
            CREATE TABLE IF NOT EXISTS checks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                connected INTEGER NOT NULL,
                latency_ms REAL,
                speed_mbps REAL,
                packet_loss_pct REAL,
                dns_resolution_ms REAL,
                status TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS site_checks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                check_id INTEGER NOT NULL,
                url TEXT NOT NULL,
                response_time_ms REAL,
                status_code INTEGER,
                dns_time_ms REAL,
                error TEXT,
                FOREIGN KEY (check_id) REFERENCES checks(id)
            );

            CREATE TABLE IF NOT EXISTS site_baselines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT NOT NULL UNIQUE,
                mean_ms REAL NOT NULL,
                stddev_ms REAL NOT NULL,
                sample_count INTEGER NOT NULL,
                last_updated TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_checks_timestamp ON checks(timestamp);
            CREATE INDEX IF NOT EXISTS idx_site_checks_url_timestamp ON site_checks(url, timestamp);
        """)

    def record_check(
        self,
        connected: bool,
        latency_ms: float | None,
        speed_mbps: float | None,
        packet_loss_pct: float | None,
        dns_resolution_ms: float | None,
        status: str,
    ) -> int:
        """Record an overall connectivity check. Returns the check row id."""
        cursor = self._conn.execute(
            """INSERT INTO checks
               (timestamp, connected, latency_ms, speed_mbps,
                packet_loss_pct, dns_resolution_ms, status)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                datetime.now(timezone.utc).isoformat(),
                int(connected),
                latency_ms,
                speed_mbps,
                packet_loss_pct,
                dns_resolution_ms,
                status,
            ),
        )
        self._conn.commit()
        return cursor.lastrowid

    def record_site_check(
        self,
        check_id: int,
        url: str,
        response_time_ms: float | None,
        status_code: int | None,
        dns_time_ms: float | None,
        error: str | None,
    ) -> int:
        """Record a site-specific check result. Returns the row id."""
        cursor = self._conn.execute(
            """INSERT INTO site_checks
               (timestamp, check_id, url, response_time_ms, status_code, dns_time_ms, error)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                datetime.now(timezone.utc).isoformat(),
                check_id,
                url,
                response_time_ms,
                status_code,
                dns_time_ms,
                error,
            ),
        )
        self._conn.commit()
        return cursor.lastrowid

    def get_site_baseline(self, url: str) -> dict | None:
        """Return the stored baseline for a URL, or None if not yet computed."""
        cursor = self._conn.execute(
            "SELECT mean_ms, stddev_ms, sample_count, last_updated FROM site_baselines WHERE url=?",
            (url,),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return dict(row)

    def update_site_baseline(
        self,
        url: str,
        mean_ms: float,
        stddev_ms: float,
        sample_count: int,
    ) -> None:
        """Insert or update the baseline for a URL."""
        self._conn.execute(
            """INSERT INTO site_baselines (url, mean_ms, stddev_ms, sample_count, last_updated)
               VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(url) DO UPDATE SET
                   mean_ms=excluded.mean_ms,
                   stddev_ms=excluded.stddev_ms,
                   sample_count=excluded.sample_count,
                   last_updated=excluded.last_updated""",
            (url, mean_ms, stddev_ms, sample_count, datetime.now(timezone.utc).isoformat()),
        )
        self._conn.commit()

    def get_recent_site_checks(self, url: str, limit: int = 100) -> list[dict]:
        """Return recent site checks for a URL, most recent first."""
        cursor = self._conn.execute(
            """SELECT timestamp, url, response_time_ms, status_code, dns_time_ms, error
               FROM site_checks WHERE url=? ORDER BY timestamp DESC LIMIT ?""",
            (url, limit),
        )
        return [dict(row) for row in cursor.fetchall()]

    def get_recent_checks(self, limit: int = 100) -> list[dict]:
        """Return recent overall checks, most recent first."""
        cursor = self._conn.execute(
            """SELECT timestamp, connected, latency_ms, speed_mbps,
                      packet_loss_pct, dns_resolution_ms, status
               FROM checks ORDER BY timestamp DESC LIMIT ?""",
            (limit,),
        )
        return [dict(row) for row in cursor.fetchall()]

    def close(self) -> None:
        """Close the database connection."""
        self._conn.close()
