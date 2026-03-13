"""Tests for adaptive baseline computation and outlier detection."""

import math
from pathlib import Path

from baseline import BaselineAnalyzer
from history import HistoryDB


class TestBaselineComputation:
    """Test computing baselines from healthy check data."""

    def test_compute_baseline_not_enough_samples(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        analyzer = BaselineAnalyzer(db, min_samples=20, threshold_sigma=2.0)
        # Only 5 samples, below min_samples=20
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
        result = analyzer.compute_baseline("https://example.com")
        assert result is None
        db.close()

    def test_compute_baseline_sufficient_samples(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        analyzer = BaselineAnalyzer(db, min_samples=5, threshold_sigma=2.0)
        for _i in range(10):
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
                response_time_ms=100.0,
                status_code=200,
                dns_time_ms=10.0,
                error=None,
            )
        result = analyzer.compute_baseline("https://example.com")
        assert result is not None
        assert result["mean_ms"] == 100.0
        assert result["stddev_ms"] == 0.0
        assert result["sample_count"] == 10
        db.close()

    def test_compute_baseline_correct_stats(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        analyzer = BaselineAnalyzer(db, min_samples=3, threshold_sigma=2.0)
        values = [100.0, 110.0, 120.0, 130.0, 140.0]
        for v in values:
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
                response_time_ms=v,
                status_code=200,
                dns_time_ms=10.0,
                error=None,
            )
        result = analyzer.compute_baseline("https://example.com")
        assert result is not None
        expected_mean = 120.0
        expected_stddev = math.sqrt(sum((v - 120) ** 2 for v in values) / len(values))
        assert abs(result["mean_ms"] - expected_mean) < 0.01
        assert abs(result["stddev_ms"] - expected_stddev) < 0.01
        db.close()

    def test_compute_baseline_only_uses_ok_checks(self, tmp_db_path: Path) -> None:
        """Baseline should only be computed from checks with status 'ok'."""
        db = HistoryDB(tmp_db_path)
        analyzer = BaselineAnalyzer(db, min_samples=3, threshold_sigma=2.0)
        # 5 healthy checks with response_time 100
        for _ in range(5):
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
                response_time_ms=100.0,
                status_code=200,
                dns_time_ms=10.0,
                error=None,
            )
        # 5 degraded checks with response_time 500 -- should be excluded
        for _ in range(5):
            check_id = db.record_check(
                connected=True,
                latency_ms=200.0,
                speed_mbps=5.0,
                packet_loss_pct=10.0,
                dns_resolution_ms=50.0,
                status="degraded",
            )
            db.record_site_check(
                check_id=check_id,
                url="https://example.com",
                response_time_ms=500.0,
                status_code=200,
                dns_time_ms=10.0,
                error=None,
            )
        result = analyzer.compute_baseline("https://example.com")
        assert result is not None
        assert result["mean_ms"] == 100.0
        assert result["sample_count"] == 5
        db.close()

    def test_compute_baseline_excludes_errors(self, tmp_db_path: Path) -> None:
        """Site checks with errors should not contribute to baseline."""
        db = HistoryDB(tmp_db_path)
        analyzer = BaselineAnalyzer(db, min_samples=3, threshold_sigma=2.0)
        for _ in range(5):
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
                response_time_ms=100.0,
                status_code=200,
                dns_time_ms=10.0,
                error=None,
            )
        # Error entries during ok checks -- should be excluded
        for _ in range(3):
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
                response_time_ms=None,
                status_code=None,
                dns_time_ms=None,
                error="Connection timed out",
            )
        result = analyzer.compute_baseline("https://example.com")
        assert result["sample_count"] == 5
        assert result["mean_ms"] == 100.0
        db.close()


class TestOutlierDetection:
    """Test detecting degraded response times."""

    def test_is_outlier_returns_false_for_normal(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        analyzer = BaselineAnalyzer(db, min_samples=3, threshold_sigma=2.0)
        db.update_site_baseline(
            "https://example.com",
            mean_ms=100.0,
            stddev_ms=10.0,
            sample_count=50,
        )
        assert analyzer.is_outlier("https://example.com", 110.0) is False
        db.close()

    def test_is_outlier_returns_true_for_degraded(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        analyzer = BaselineAnalyzer(db, min_samples=3, threshold_sigma=2.0)
        db.update_site_baseline(
            "https://example.com",
            mean_ms=100.0,
            stddev_ms=10.0,
            sample_count=50,
        )
        # 125 > 100 + 2*10 = 120
        assert analyzer.is_outlier("https://example.com", 125.0) is True
        db.close()

    def test_is_outlier_returns_none_when_no_baseline(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        analyzer = BaselineAnalyzer(db, min_samples=3, threshold_sigma=2.0)
        result = analyzer.is_outlier("https://unknown.com", 100.0)
        assert result is None
        db.close()

    def test_is_outlier_with_zero_stddev(self, tmp_db_path: Path) -> None:
        """When stddev is 0, any value above mean should be an outlier."""
        db = HistoryDB(tmp_db_path)
        analyzer = BaselineAnalyzer(db, min_samples=3, threshold_sigma=2.0)
        db.update_site_baseline(
            "https://example.com",
            mean_ms=100.0,
            stddev_ms=0.0,
            sample_count=50,
        )
        # With stddev=0, use a minimum threshold of 10% of mean
        assert analyzer.is_outlier("https://example.com", 100.0) is False
        assert analyzer.is_outlier("https://example.com", 115.0) is True
        db.close()

    def test_is_outlier_respects_threshold_sigma(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        analyzer = BaselineAnalyzer(db, min_samples=3, threshold_sigma=3.0)
        db.update_site_baseline(
            "https://example.com",
            mean_ms=100.0,
            stddev_ms=10.0,
            sample_count=50,
        )
        # 125 < 100 + 3*10 = 130, so not an outlier at 3-sigma
        assert analyzer.is_outlier("https://example.com", 125.0) is False
        # 135 > 130, so is an outlier
        assert analyzer.is_outlier("https://example.com", 135.0) is True
        db.close()


class TestUpdateBaselines:
    """Test the update_all_baselines convenience method."""

    def test_update_stores_baselines(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        analyzer = BaselineAnalyzer(db, min_samples=3, threshold_sigma=2.0)
        urls = ["https://example.com", "https://github.com"]
        for url in urls:
            for _ in range(5):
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
                    url=url,
                    response_time_ms=100.0,
                    status_code=200,
                    dns_time_ms=10.0,
                    error=None,
                )
        analyzer.update_all_baselines(urls)
        for url in urls:
            baseline = db.get_site_baseline(url)
            assert baseline is not None
            assert baseline["mean_ms"] == 100.0
        db.close()

    def test_update_skips_insufficient_data(self, tmp_db_path: Path) -> None:
        db = HistoryDB(tmp_db_path)
        analyzer = BaselineAnalyzer(db, min_samples=20, threshold_sigma=2.0)
        # Only 2 samples
        for _ in range(2):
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
                response_time_ms=100.0,
                status_code=200,
                dns_time_ms=10.0,
                error=None,
            )
        analyzer.update_all_baselines(["https://example.com"])
        assert db.get_site_baseline("https://example.com") is None
        db.close()
