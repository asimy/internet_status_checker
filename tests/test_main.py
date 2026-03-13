"""Tests for main app display updates with enhanced CheckResult."""

from unittest.mock import MagicMock, patch

from checker import CheckResult, SiteCheckResult


class TestUpdateDisplay:
    """Test that the app displays new fields."""

    @patch("main.rumps.App.__init__", return_value=None)
    @patch("main.rumps.Timer")
    @patch("main.CheckOrchestrator")
    def test_displays_packet_loss(
        self, mock_orch_cls: MagicMock, mock_timer: MagicMock, mock_app_init: MagicMock
    ) -> None:
        from main import InternetStatusApp

        app = InternetStatusApp.__new__(InternetStatusApp)
        app.name = "Internet Status"
        app.title = ""
        app.config = MagicMock()
        app.orchestrator = MagicMock()
        app.status_item = MagicMock()
        app.speed_item = MagicMock()
        app.latency_item = MagicMock()
        app.packet_loss_item = MagicMock()
        app.dns_item = MagicMock()
        app.site_items = {}

        result = CheckResult(
            connected=True, latency_ms=25.0, speed_mbps=50.0,
            packet_loss_pct=5.0, dns_resolution_ms=12.0,
        )
        app.update_display(result)
        assert "5.0" in app.packet_loss_item.title

    @patch("main.rumps.App.__init__", return_value=None)
    @patch("main.rumps.Timer")
    @patch("main.CheckOrchestrator")
    def test_displays_dns_resolution(
        self, mock_orch_cls: MagicMock, mock_timer: MagicMock, mock_app_init: MagicMock
    ) -> None:
        from main import InternetStatusApp

        app = InternetStatusApp.__new__(InternetStatusApp)
        app.name = "Internet Status"
        app.title = ""
        app.config = MagicMock()
        app.orchestrator = MagicMock()
        app.status_item = MagicMock()
        app.speed_item = MagicMock()
        app.latency_item = MagicMock()
        app.packet_loss_item = MagicMock()
        app.dns_item = MagicMock()
        app.site_items = {}

        result = CheckResult(
            connected=True, latency_ms=25.0, speed_mbps=50.0,
            packet_loss_pct=0.0, dns_resolution_ms=12.0,
        )
        app.update_display(result)
        assert "12.0" in app.dns_item.title

    @patch("main.rumps.App.__init__", return_value=None)
    @patch("main.rumps.Timer")
    @patch("main.CheckOrchestrator")
    def test_displays_site_results(
        self, mock_orch_cls: MagicMock, mock_timer: MagicMock, mock_app_init: MagicMock
    ) -> None:
        from main import InternetStatusApp

        app = InternetStatusApp.__new__(InternetStatusApp)
        app.name = "Internet Status"
        app.title = ""
        app.config = MagicMock()
        app.config.watch_sites = ["https://example.com"]
        app.orchestrator = MagicMock()
        app.status_item = MagicMock()
        app.speed_item = MagicMock()
        app.latency_item = MagicMock()
        app.packet_loss_item = MagicMock()
        app.dns_item = MagicMock()
        app.site_items = {"https://example.com": MagicMock()}

        result = CheckResult(
            connected=True, latency_ms=25.0, speed_mbps=50.0,
            site_results=[SiteCheckResult(
                url="https://example.com", response_time_ms=150.0,
                status_code=200, dns_time_ms=10.0,
            )],
        )
        app.update_display(result)
        assert "150.0" in app.site_items["https://example.com"].title
