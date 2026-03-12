"""Tests for enhanced checker with site monitoring, DNS, and packet loss."""

from unittest.mock import MagicMock, patch

from checker import (
    CheckResult,
    SiteCheckResult,
    check_site,
    measure_dns_resolution,
    ping_host_extended,
)
from config import Config


class TestSiteCheckResult:
    """Test the SiteCheckResult dataclass."""

    def test_site_check_result_fields(self) -> None:
        result = SiteCheckResult(
            url="https://example.com",
            response_time_ms=150.0,
            status_code=200,
            dns_time_ms=10.0,
            error=None,
        )
        assert result.url == "https://example.com"
        assert result.response_time_ms == 150.0
        assert result.status_code == 200
        assert result.dns_time_ms == 10.0
        assert result.error is None

    def test_site_check_result_with_error(self) -> None:
        result = SiteCheckResult(
            url="https://down.example.com",
            response_time_ms=None,
            status_code=None,
            dns_time_ms=None,
            error="Connection refused",
        )
        assert result.error == "Connection refused"
        assert result.response_time_ms is None


class TestCheckResultEnhanced:
    """Test that CheckResult now includes additional fields."""

    def test_check_result_has_packet_loss(self) -> None:
        result = CheckResult(
            connected=True,
            latency_ms=25.0,
            speed_mbps=50.0,
            packet_loss_pct=0.0,
        )
        assert result.packet_loss_pct == 0.0

    def test_check_result_has_dns_resolution_ms(self) -> None:
        result = CheckResult(
            connected=True,
            latency_ms=25.0,
            speed_mbps=50.0,
            dns_resolution_ms=12.0,
        )
        assert result.dns_resolution_ms == 12.0

    def test_check_result_has_site_results(self) -> None:
        site = SiteCheckResult(
            url="https://example.com",
            response_time_ms=100.0,
            status_code=200,
            dns_time_ms=10.0,
        )
        result = CheckResult(
            connected=True,
            latency_ms=25.0,
            speed_mbps=50.0,
            site_results=[site],
        )
        assert len(result.site_results) == 1
        assert result.site_results[0].url == "https://example.com"

    def test_check_result_defaults_site_results_empty(self) -> None:
        result = CheckResult(connected=True)
        assert result.site_results == []

    def test_check_result_defaults_packet_loss_none(self) -> None:
        result = CheckResult(connected=True)
        assert result.packet_loss_pct is None

    def test_check_result_defaults_dns_resolution_none(self) -> None:
        result = CheckResult(connected=True)
        assert result.dns_resolution_ms is None


class TestMeasureDnsResolution:
    """Test DNS resolution timing."""

    @patch("checker.socket.getaddrinfo")
    def test_returns_time_on_success(self, mock_getaddrinfo: MagicMock) -> None:
        mock_getaddrinfo.return_value = [
            (2, 1, 6, "", ("93.184.216.34", 443))
        ]
        result = measure_dns_resolution("example.com")
        assert result is not None
        assert isinstance(result, float)
        assert result >= 0

    @patch("checker.socket.getaddrinfo", side_effect=OSError("DNS failed"))
    def test_returns_none_on_failure(self, mock_getaddrinfo: MagicMock) -> None:
        result = measure_dns_resolution("nonexistent.invalid")
        assert result is None


class TestPingHostExtended:
    """Test extended ping with packet loss measurement."""

    @patch("checker.subprocess.run")
    def test_returns_latency_and_loss(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout=(
                "PING 8.8.8.8 (8.8.8.8): 56 data bytes\n"
                "64 bytes from 8.8.8.8: icmp_seq=0 ttl=117 time=12.3 ms\n"
                "64 bytes from 8.8.8.8: icmp_seq=1 ttl=117 time=13.1 ms\n"
                "64 bytes from 8.8.8.8: icmp_seq=2 ttl=117 time=11.8 ms\n"
                "\n"
                "--- 8.8.8.8 ping statistics ---\n"
                "3 packets transmitted, 3 packets received, 0.0% packet loss\n"
                "round-trip min/avg/max/stddev = 11.8/12.4/13.1/0.5 ms\n"
            ),
        )
        latency, loss = ping_host_extended("8.8.8.8", count=3)
        assert latency is not None
        assert abs(latency - 12.4) < 0.1
        assert loss == 0.0

    @patch("checker.subprocess.run")
    def test_partial_loss(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout=(
                "PING 8.8.8.8 (8.8.8.8): 56 data bytes\n"
                "64 bytes from 8.8.8.8: icmp_seq=0 ttl=117 time=12.3 ms\n"
                "\n"
                "--- 8.8.8.8 ping statistics ---\n"
                "3 packets transmitted, 1 packets received, 66.7% packet loss\n"
                "round-trip min/avg/max/stddev = 12.3/12.3/12.3/0.0 ms\n"
            ),
        )
        latency, loss = ping_host_extended("8.8.8.8", count=3)
        assert latency is not None
        assert abs(loss - 66.7) < 0.1

    @patch("checker.subprocess.run")
    def test_total_loss(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(
            returncode=2,
            stdout=(
                "PING 8.8.8.8 (8.8.8.8): 56 data bytes\n"
                "\n"
                "--- 8.8.8.8 ping statistics ---\n"
                "3 packets transmitted, 0 packets received, 100.0% packet loss\n"
            ),
        )
        latency, loss = ping_host_extended("8.8.8.8", count=3)
        assert latency is None
        assert loss == 100.0

    @patch("checker.subprocess.run", side_effect=Exception("process error"))
    def test_returns_none_on_exception(self, mock_run: MagicMock) -> None:
        latency, loss = ping_host_extended("8.8.8.8", count=3)
        assert latency is None
        assert loss is None


class TestCheckSite:
    """Test individual site checking."""

    @patch("checker.requests.get")
    def test_successful_check(self, mock_get: MagicMock) -> None:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.elapsed.total_seconds.return_value = 0.15
        mock_get.return_value = mock_response

        result = check_site("https://example.com")
        assert result.url == "https://example.com"
        assert result.status_code == 200
        assert result.response_time_ms is not None
        assert result.error is None

    @patch("checker.requests.get", side_effect=Exception("Connection refused"))
    def test_failed_check(self, mock_get: MagicMock) -> None:
        result = check_site("https://down.example.com")
        assert result.url == "https://down.example.com"
        assert result.error is not None
        assert result.response_time_ms is None
        assert result.status_code is None

    @patch("checker.socket.getaddrinfo")
    @patch("checker.requests.get")
    def test_includes_dns_time(self, mock_get: MagicMock, mock_dns: MagicMock) -> None:
        mock_dns.return_value = [(2, 1, 6, "", ("93.184.216.34", 443))]
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.elapsed.total_seconds.return_value = 0.15
        mock_get.return_value = mock_response

        result = check_site("https://example.com")
        assert result.dns_time_ms is not None
