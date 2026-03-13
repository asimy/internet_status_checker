"""Tests for main app display updates with enhanced CheckResult."""

from types import SimpleNamespace

from checker import CheckResult, SiteCheckResult


def _make_app_shell():
    """Create a minimal object that has the attributes update_display needs."""
    from main import InternetStatusApp

    app = SimpleNamespace()

    # Bind the unbound method
    app.update_display = lambda result: InternetStatusApp.update_display(app, result)

    app.TITLE_OK = InternetStatusApp.TITLE_OK
    app.TITLE_SLOW = InternetStatusApp.TITLE_SLOW
    app.TITLE_DOWN = InternetStatusApp.TITLE_DOWN

    app.title = ""
    app.config = SimpleNamespace(
        speed_threshold_mbps=10.0,
        latency_threshold_ms=100.0,
        watch_sites=[],
    )

    app.status_item = SimpleNamespace(title="")
    app.speed_item = SimpleNamespace(title="")
    app.latency_item = SimpleNamespace(title="")
    app.packet_loss_item = SimpleNamespace(title="")
    app.dns_item = SimpleNamespace(title="")
    app.site_items = {}

    return app


class TestUpdateDisplay:
    """Test that the app displays new fields."""

    def test_displays_packet_loss(self) -> None:
        app = _make_app_shell()
        result = CheckResult(
            connected=True,
            latency_ms=25.0,
            speed_mbps=50.0,
            packet_loss_pct=5.0,
            dns_resolution_ms=12.0,
        )
        app.update_display(result)
        assert "5.0" in app.packet_loss_item.title

    def test_displays_dns_resolution(self) -> None:
        app = _make_app_shell()
        result = CheckResult(
            connected=True,
            latency_ms=25.0,
            speed_mbps=50.0,
            packet_loss_pct=0.0,
            dns_resolution_ms=12.0,
        )
        app.update_display(result)
        assert "12.0" in app.dns_item.title

    def test_displays_site_results(self) -> None:
        app = _make_app_shell()
        app.config.watch_sites = ["https://example.com"]
        app.site_items = {"https://example.com": SimpleNamespace(title="")}

        result = CheckResult(
            connected=True,
            latency_ms=25.0,
            speed_mbps=50.0,
            site_results=[
                SiteCheckResult(
                    url="https://example.com",
                    response_time_ms=150.0,
                    status_code=200,
                    dns_time_ms=10.0,
                )
            ],
        )
        app.update_display(result)
        assert "150.0" in app.site_items["https://example.com"].title

    def test_displays_disconnected(self) -> None:
        app = _make_app_shell()
        result = CheckResult(connected=False, error="No connectivity")
        app.update_display(result)
        assert "Disconnected" in app.status_item.title
        assert app.packet_loss_item.title == "Packet Loss: --"
        assert app.dns_item.title == "DNS: --"

    def test_displays_degraded_status(self) -> None:
        app = _make_app_shell()
        result = CheckResult(
            connected=True,
            latency_ms=25.0,
            speed_mbps=3.0,
        )
        app.update_display(result)
        assert "Degraded" in app.status_item.title
