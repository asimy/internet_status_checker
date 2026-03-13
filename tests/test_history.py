"""Tests for the history storage module."""

import sqlite3
from pathlib import Path

from history import HistoryDB


class TestHistoryDBInit:
    """Test database creation and schema."""

    def test_creates_database_file(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        db.close()
        assert tmp_db_path.exists()

    def test_creates_checks_table(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        conn = sqlite3.connect(tmp_db_path)
        cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='checks'")
        assert cursor.fetchone() is not None
        conn.close()
        db.close()

    def test_creates_site_checks_table(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        conn = sqlite3.connect(tmp_db_path)
        cursor = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='site_checks'"
        )
        assert cursor.fetchone() is not None
        conn.close()
        db.close()

    def test_creates_site_baselines_table(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        conn = sqlite3.connect(tmp_db_path)
        cursor = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='site_baselines'"
        )
        assert cursor.fetchone() is not None
        conn.close()
        db.close()

    def test_checks_table_schema(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        conn = sqlite3.connect(tmp_db_path)
        cursor = conn.execute("PRAGMA table_info(checks)")
        columns = {row[1] for row in cursor.fetchall()}
        assert columns == {
            "id",
            "timestamp",
            "connected",
            "latency_ms",
            "speed_mbps",
            "packet_loss_pct",
            "dns_resolution_ms",
            "status",
        }
        conn.close()
        db.close()

    def test_site_checks_table_schema(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        conn = sqlite3.connect(tmp_db_path)
        cursor = conn.execute("PRAGMA table_info(site_checks)")
        columns = {row[1] for row in cursor.fetchall()}
        assert columns == {
            "id",
            "timestamp",
            "check_id",
            "url",
            "response_time_ms",
            "status_code",
            "dns_time_ms",
            "error",
        }
        conn.close()
        db.close()

    def test_site_baselines_table_schema(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        conn = sqlite3.connect(tmp_db_path)
        cursor = conn.execute("PRAGMA table_info(site_baselines)")
        columns = {row[1] for row in cursor.fetchall()}
        assert columns == {
            "id",
            "url",
            "mean_ms",
            "stddev_ms",
            "sample_count",
            "last_updated",
        }
        conn.close()
        db.close()


class TestRecordCheck:
    """Test recording check results."""

    def test_record_check_returns_id(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        check_id = db.record_check(
            connected=True,
            latency_ms=25.0,
            speed_mbps=50.0,
            packet_loss_pct=0.0,
            dns_resolution_ms=12.0,
            status="ok",
        )
        assert isinstance(check_id, int)
        assert check_id > 0
        db.close()

    def test_record_check_persists(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        db.record_check(
            connected=True,
            latency_ms=25.0,
            speed_mbps=50.0,
            packet_loss_pct=0.0,
            dns_resolution_ms=12.0,
            status="ok",
        )
        conn = sqlite3.connect(tmp_db_path)
        cursor = conn.execute("SELECT connected, latency_ms, speed_mbps, status FROM checks")
        row = cursor.fetchone()
        assert row == (1, 25.0, 50.0, "ok")
        conn.close()
        db.close()

    def test_record_check_with_none_values(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        check_id = db.record_check(
            connected=False,
            latency_ms=None,
            speed_mbps=None,
            packet_loss_pct=None,
            dns_resolution_ms=None,
            status="down",
        )
        conn = sqlite3.connect(tmp_db_path)
        cursor = conn.execute(
            "SELECT connected, latency_ms, speed_mbps FROM checks WHERE id=?",
            (check_id,),
        )
        row = cursor.fetchone()
        assert row == (0, None, None)
        conn.close()
        db.close()

    def test_record_check_auto_timestamps(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        db.record_check(
            connected=True,
            latency_ms=25.0,
            speed_mbps=50.0,
            packet_loss_pct=0.0,
            dns_resolution_ms=12.0,
            status="ok",
        )
        conn = sqlite3.connect(tmp_db_path)
        cursor = conn.execute("SELECT timestamp FROM checks")
        row = cursor.fetchone()
        assert row[0] is not None
        conn.close()
        db.close()


class TestRecordSiteCheck:
    """Test recording site-specific check results."""

    def test_record_site_check(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        check_id = db.record_check(
            connected=True,
            latency_ms=25.0,
            speed_mbps=50.0,
            packet_loss_pct=0.0,
            dns_resolution_ms=12.0,
            status="ok",
        )
        db.record_site_check(
            check_id=check_id,
            url="https://example.com",
            response_time_ms=150.0,
            status_code=200,
            dns_time_ms=10.0,
            error=None,
        )
        conn = sqlite3.connect(tmp_db_path)
        cursor = conn.execute(
            "SELECT check_id, url, response_time_ms, status_code FROM site_checks"
        )
        row = cursor.fetchone()
        assert row == (check_id, "https://example.com", 150.0, 200)
        conn.close()
        db.close()

    def test_record_site_check_with_error(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        check_id = db.record_check(
            connected=True,
            latency_ms=25.0,
            speed_mbps=50.0,
            packet_loss_pct=0.0,
            dns_resolution_ms=12.0,
            status="ok",
        )
        db.record_site_check(
            check_id=check_id,
            url="https://down.example.com",
            response_time_ms=None,
            status_code=None,
            dns_time_ms=None,
            error="Connection timed out",
        )
        conn = sqlite3.connect(tmp_db_path)
        cursor = conn.execute(
            "SELECT error FROM site_checks WHERE url=?", ("https://down.example.com",)
        )
        row = cursor.fetchone()
        assert row[0] == "Connection timed out"
        conn.close()
        db.close()


class TestGetSiteBaseline:
    """Test baseline retrieval and updates."""

    def test_get_baseline_returns_none_when_missing(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        result = db.get_site_baseline("https://example.com")
        assert result is None
        db.close()

    def test_update_and_get_baseline(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        db.update_site_baseline(
            url="https://example.com",
            mean_ms=120.0,
            stddev_ms=15.0,
            sample_count=50,
        )
        baseline = db.get_site_baseline("https://example.com")
        assert baseline is not None
        assert baseline["mean_ms"] == 120.0
        assert baseline["stddev_ms"] == 15.0
        assert baseline["sample_count"] == 50
        db.close()

    def test_update_baseline_overwrites(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        db.update_site_baseline(
            url="https://example.com",
            mean_ms=100.0,
            stddev_ms=10.0,
            sample_count=20,
        )
        db.update_site_baseline(
            url="https://example.com",
            mean_ms=110.0,
            stddev_ms=12.0,
            sample_count=40,
        )
        baseline = db.get_site_baseline("https://example.com")
        assert baseline["mean_ms"] == 110.0
        assert baseline["sample_count"] == 40
        db.close()


class TestGetRecentSiteChecks:
    """Test querying historical site check data."""

    def test_get_recent_site_checks_empty(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        results = db.get_recent_site_checks("https://example.com", limit=10)
        assert results == []
        db.close()

    def test_get_recent_site_checks_returns_data(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        check_id = db.record_check(
            connected=True,
            latency_ms=25.0,
            speed_mbps=50.0,
            packet_loss_pct=0.0,
            dns_resolution_ms=12.0,
            status="ok",
        )
        db.record_site_check(
            check_id=check_id,
            url="https://example.com",
            response_time_ms=150.0,
            status_code=200,
            dns_time_ms=10.0,
            error=None,
        )
        results = db.get_recent_site_checks("https://example.com", limit=10)
        assert len(results) == 1
        assert results[0]["response_time_ms"] == 150.0
        db.close()

    def test_get_recent_site_checks_respects_limit(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        for i in range(5):
            check_id = db.record_check(
                connected=True,
                latency_ms=25.0,
                speed_mbps=50.0,
                packet_loss_pct=0.0,
                dns_resolution_ms=12.0,
                status="ok",
            )
            db.record_site_check(
                check_id=check_id,
                url="https://example.com",
                response_time_ms=100.0 + i,
                status_code=200,
                dns_time_ms=10.0,
                error=None,
            )
        results = db.get_recent_site_checks("https://example.com", limit=3)
        assert len(results) == 3
        db.close()

    def test_get_recent_site_checks_most_recent_first(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        for i in range(3):
            check_id = db.record_check(
                connected=True,
                latency_ms=25.0,
                speed_mbps=50.0,
                packet_loss_pct=0.0,
                dns_resolution_ms=12.0,
                status="ok",
            )
            db.record_site_check(
                check_id=check_id,
                url="https://example.com",
                response_time_ms=100.0 + i,
                status_code=200,
                dns_time_ms=10.0,
                error=None,
            )
        results = db.get_recent_site_checks("https://example.com", limit=3)
        # Most recent (102.0) should be first
        assert results[0]["response_time_ms"] == 102.0
        db.close()


class TestGetRecentChecks:
    """Test querying overall check history."""

    def test_get_recent_checks_empty(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        results = db.get_recent_checks(limit=10)
        assert results == []
        db.close()

    def test_get_recent_checks_returns_data(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        db.record_check(
            connected=True,
            latency_ms=25.0,
            speed_mbps=50.0,
            packet_loss_pct=0.0,
            dns_resolution_ms=12.0,
            status="ok",
        )
        results = db.get_recent_checks(limit=10)
        assert len(results) == 1
        assert results[0]["latency_ms"] == 25.0
        db.close()
