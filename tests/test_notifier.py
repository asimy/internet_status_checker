"""Tests for enhanced notifier with site degradation alerts."""

from unittest.mock import MagicMock, patch

from checker import CheckResult, SiteCheckResult
from config import Config
from notifier import Notifier


class TestSiteDegradationNotifications:
    """Test notifications for site-specific degradation."""

    def _make_config(self) -> Config:
        return Config(
            watch_sites=["https://example.com"],
            baseline_threshold_sigma=2.0,
            baseline_min_samples=5,
        )

    @patch("notifier.rumps.notification")
    def test_notifies_on_site_degradation(self, mock_notify: MagicMock) -> None:
        config = self._make_config()
        notifier = Notifier(config)
        site_result = SiteCheckResult(
            url="https://example.com",
            response_time_ms=500.0,
            status_code=200,
            dns_time_ms=10.0,
        )
        result = CheckResult(
            connected=True,
            latency_ms=25.0,
            speed_mbps=50.0,
            site_results=[site_result],
        )
        # Provide outlier info: site is degraded
        notifier.process_result(result, site_outliers={"https://example.com": True})
        mock_notify.assert_called()
        call_kwargs = mock_notify.call_args
        assert "example.com" in call_kwargs.kwargs.get("message", "") or "example.com" in (
            call_kwargs.args[2] if len(call_kwargs.args) > 2 else ""
        )

    @patch("notifier.rumps.notification")
    def test_no_notification_when_site_normal(self, mock_notify: MagicMock) -> None:
        config = self._make_config()
        notifier = Notifier(config)
        site_result = SiteCheckResult(
            url="https://example.com",
            response_time_ms=100.0,
            status_code=200,
            dns_time_ms=10.0,
        )
        result = CheckResult(
            connected=True,
            latency_ms=25.0,
            speed_mbps=50.0,
            site_results=[site_result],
        )
        notifier.process_result(result, site_outliers={"https://example.com": False})
        # Should not be called for site degradation (may be called for other reasons)
        for call in mock_notify.call_args_list:
            title = call.kwargs.get("title", call.args[0] if call.args else "")
            assert "Site" not in title

    @patch("notifier.rumps.notification")
    def test_debounces_site_notifications(self, mock_notify: MagicMock) -> None:
        config = self._make_config()
        notifier = Notifier(config)
        site_result = SiteCheckResult(
            url="https://example.com",
            response_time_ms=500.0,
            status_code=200,
            dns_time_ms=10.0,
        )
        result = CheckResult(
            connected=True,
            latency_ms=25.0,
            speed_mbps=50.0,
            site_results=[site_result],
        )
        outliers = {"https://example.com": True}
        # First call should notify
        notifier.process_result(result, site_outliers=outliers)
        first_count = mock_notify.call_count
        assert first_count > 0
        # Second immediate call should be debounced
        notifier.process_result(result, site_outliers=outliers)
        assert mock_notify.call_count == first_count

    @patch("notifier.rumps.notification")
    def test_notifies_on_site_recovery(self, mock_notify: MagicMock) -> None:
        config = self._make_config()
        notifier = Notifier(config)
        # First: site is degraded
        degraded_result = CheckResult(
            connected=True,
            latency_ms=25.0,
            speed_mbps=50.0,
            site_results=[
                SiteCheckResult(
                    url="https://example.com",
                    response_time_ms=500.0,
                    status_code=200,
                    dns_time_ms=10.0,
                )
            ],
        )
        notifier.process_result(degraded_result, site_outliers={"https://example.com": True})
        mock_notify.reset_mock()
        # Manually reset debounce for testing recovery
        notifier.state.last_site_degraded_notify.clear()
        # Now: site recovers
        normal_result = CheckResult(
            connected=True,
            latency_ms=25.0,
            speed_mbps=50.0,
            site_results=[
                SiteCheckResult(
                    url="https://example.com",
                    response_time_ms=100.0,
                    status_code=200,
                    dns_time_ms=10.0,
                )
            ],
        )
        notifier.process_result(normal_result, site_outliers={"https://example.com": False})
        # Should notify recovery
        called_titles = [
            call.kwargs.get("title", call.args[0] if call.args else "")
            for call in mock_notify.call_args_list
        ]
        assert any("Recovered" in t or "recovered" in t.lower() for t in called_titles)


class TestPacketLossNotification:
    """Test notifications for packet loss."""

    @patch("notifier.rumps.notification")
    def test_notifies_on_high_packet_loss(self, mock_notify: MagicMock) -> None:
        config = Config()
        notifier = Notifier(config)
        result = CheckResult(
            connected=True,
            latency_ms=25.0,
            speed_mbps=50.0,
            packet_loss_pct=25.0,
        )
        notifier.process_result(result)
        called_titles = [
            call.kwargs.get("title", call.args[0] if call.args else "")
            for call in mock_notify.call_args_list
        ]
        assert any("Packet Loss" in t for t in called_titles)

    @patch("notifier.rumps.notification")
    def test_no_notification_on_zero_packet_loss(self, mock_notify: MagicMock) -> None:
        config = Config()
        notifier = Notifier(config)
        result = CheckResult(
            connected=True,
            latency_ms=25.0,
            speed_mbps=50.0,
            packet_loss_pct=0.0,
        )
        notifier.process_result(result)
        called_titles = [
            call.kwargs.get("title", call.args[0] if call.args else "")
            for call in mock_notify.call_args_list
        ]
        assert not any("Packet Loss" in t for t in called_titles)


class TestBackwardCompatibility:
    """Ensure process_result still works without site_outliers argument."""

    @patch("notifier.rumps.notification")
    def test_process_result_without_outliers(self, mock_notify: MagicMock) -> None:
        config = Config()
        notifier = Notifier(config)
        result = CheckResult(connected=True, latency_ms=25.0, speed_mbps=50.0)
        # Should not raise
        notifier.process_result(result)
