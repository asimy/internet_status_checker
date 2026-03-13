"""Integration tests for the check-record-analyze-notify pipeline."""

from pathlib import Path
from unittest.mock import MagicMock, patch

from checker import CheckResult, SiteCheckResult
from config import Config
from orchestrator import CheckOrchestrator


class TestCheckOrchestrator:
    """Test the orchestrator that ties check -> store -> analyze -> notify."""

    def _make_config(self, tmp_db_path: Path) -> Config:
        return Config(
            watch_sites=["https://example.com"],
            baseline_threshold_sigma=2.0,
            baseline_min_samples=3,
            db_path=str(tmp_db_path),
        )

    @patch("orchestrator.run_check")
    @patch("notifier.rumps.notification")
    def test_records_check_to_db(
        self, mock_notify: MagicMock, mock_run: MagicMock, tmp_db_path: Path
    ) -> None:
        config = self._make_config(tmp_db_path)
        mock_run.return_value = CheckResult(
            connected=True,
            latency_ms=25.0,
            speed_mbps=50.0,
            packet_loss_pct=0.0,
            dns_resolution_ms=12.0,
        )
        orch = CheckOrchestrator(config)
        orch.perform_check()
        checks = orch.db.get_recent_checks(limit=1)
        assert len(checks) == 1
        assert checks[0]["latency_ms"] == 25.0
        orch.close()

    @patch("orchestrator.run_check")
    @patch("notifier.rumps.notification")
    def test_records_site_checks_to_db(
        self, mock_notify: MagicMock, mock_run: MagicMock, tmp_db_path: Path
    ) -> None:
        config = self._make_config(tmp_db_path)
        mock_run.return_value = CheckResult(
            connected=True,
            latency_ms=25.0,
            speed_mbps=50.0,
            packet_loss_pct=0.0,
            dns_resolution_ms=12.0,
            site_results=[
                SiteCheckResult(
                    url="https://example.com",
                    response_time_ms=150.0,
                    status_code=200,
                    dns_time_ms=10.0,
                )
            ],
        )
        orch = CheckOrchestrator(config)
        orch.perform_check()
        site_checks = orch.db.get_recent_site_checks("https://example.com", limit=1)
        assert len(site_checks) == 1
        assert site_checks[0]["response_time_ms"] == 150.0
        orch.close()

    @patch("orchestrator.run_check")
    @patch("notifier.rumps.notification")
    def test_determines_status_ok(
        self, mock_notify: MagicMock, mock_run: MagicMock, tmp_db_path: Path
    ) -> None:
        config = self._make_config(tmp_db_path)
        mock_run.return_value = CheckResult(
            connected=True,
            latency_ms=25.0,
            speed_mbps=50.0,
            packet_loss_pct=0.0,
            dns_resolution_ms=12.0,
        )
        orch = CheckOrchestrator(config)
        orch.perform_check()
        checks = orch.db.get_recent_checks(limit=1)
        assert checks[0]["status"] == "ok"
        orch.close()

    @patch("orchestrator.run_check")
    @patch("notifier.rumps.notification")
    def test_determines_status_degraded(
        self, mock_notify: MagicMock, mock_run: MagicMock, tmp_db_path: Path
    ) -> None:
        config = self._make_config(tmp_db_path)
        mock_run.return_value = CheckResult(
            connected=True,
            latency_ms=25.0,
            speed_mbps=3.0,  # below threshold
            packet_loss_pct=0.0,
            dns_resolution_ms=12.0,
        )
        orch = CheckOrchestrator(config)
        orch.perform_check()
        checks = orch.db.get_recent_checks(limit=1)
        assert checks[0]["status"] == "degraded"
        orch.close()

    @patch("orchestrator.run_check")
    @patch("notifier.rumps.notification")
    def test_determines_status_down(
        self, mock_notify: MagicMock, mock_run: MagicMock, tmp_db_path: Path
    ) -> None:
        config = self._make_config(tmp_db_path)
        mock_run.return_value = CheckResult(connected=False, error="No connectivity")
        orch = CheckOrchestrator(config)
        orch.perform_check()
        checks = orch.db.get_recent_checks(limit=1)
        assert checks[0]["status"] == "down"
        orch.close()

    @patch("orchestrator.run_check")
    @patch("notifier.rumps.notification")
    def test_returns_check_result(
        self, mock_notify: MagicMock, mock_run: MagicMock, tmp_db_path: Path
    ) -> None:
        config = self._make_config(tmp_db_path)
        expected = CheckResult(
            connected=True,
            latency_ms=25.0,
            speed_mbps=50.0,
            packet_loss_pct=0.0,
            dns_resolution_ms=12.0,
        )
        mock_run.return_value = expected
        orch = CheckOrchestrator(config)
        result = orch.perform_check()
        assert result is expected
        orch.close()

    @patch("orchestrator.run_check")
    @patch("notifier.rumps.notification")
    def test_updates_baselines_periodically(
        self, mock_notify: MagicMock, mock_run: MagicMock, tmp_db_path: Path
    ) -> None:
        config = self._make_config(tmp_db_path)
        config.baseline_min_samples = 3
        mock_run.return_value = CheckResult(
            connected=True,
            latency_ms=25.0,
            speed_mbps=50.0,
            packet_loss_pct=0.0,
            dns_resolution_ms=12.0,
            site_results=[
                SiteCheckResult(
                    url="https://example.com",
                    response_time_ms=100.0,
                    status_code=200,
                    dns_time_ms=10.0,
                )
            ],
        )
        orch = CheckOrchestrator(config)
        # After enough checks, baseline should be computed
        for _ in range(5):
            orch.perform_check()
        baseline = orch.db.get_site_baseline("https://example.com")
        assert baseline is not None
        assert baseline["mean_ms"] == 100.0
        orch.close()
