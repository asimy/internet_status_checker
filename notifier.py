"""Notification handling for Internet Status Checker."""

import time
from dataclasses import dataclass, field

import rumps

from checker import CheckResult
from config import Config

# Packet loss above this percentage triggers a notification
PACKET_LOSS_THRESHOLD_PCT = 5.0


@dataclass
class NotificationState:
    """Tracks notification state to prevent spam."""

    last_disconnected_notify: float = 0
    last_reconnected_notify: float = 0
    last_slow_speed_notify: float = 0
    last_high_latency_notify: float = 0
    last_packet_loss_notify: float = 0
    last_site_degraded_notify: dict[str, float] = field(default_factory=dict)
    last_site_recovered_notify: dict[str, float] = field(default_factory=dict)
    degraded_sites: set[str] = field(default_factory=set)
    was_connected: bool = True
    debounce_seconds: float = 60.0


class Notifier:
    """Handles sending macOS notifications with debouncing."""

    def __init__(self, config: Config):
        self.config = config
        self.state = NotificationState()

    def _can_notify(self, last_time: float) -> bool:
        """Check if enough time has passed since last notification."""
        return time.time() - last_time > self.state.debounce_seconds

    def _send(self, title: str, message: str) -> None:
        """Send a macOS notification."""
        rumps.notification(
            title=title,
            subtitle="",
            message=message,
            sound=True,
        )

    def process_result(
        self,
        result: CheckResult,
        site_outliers: dict[str, bool] | None = None,
    ) -> None:
        """Process a check result and send appropriate notifications."""
        now = time.time()

        # Connection lost
        if not result.connected and self.state.was_connected:
            if self._can_notify(self.state.last_disconnected_notify):
                self._send(
                    "Internet Disconnected",
                    result.error or "Connection to internet lost",
                )
                self.state.last_disconnected_notify = now
            self.state.was_connected = False
            return

        # Connection restored
        if result.connected and not self.state.was_connected:
            if self._can_notify(self.state.last_reconnected_notify):
                self._send(
                    "Internet Connected",
                    f"Connection restored. Speed: {result.speed_mbps or 'N/A'} Mbps",
                )
                self.state.last_reconnected_notify = now
            self.state.was_connected = True

        if not result.connected:
            return

        # Slow speed warning
        if (
            result.speed_mbps is not None
            and result.speed_mbps < self.config.speed_threshold_mbps
            and self._can_notify(self.state.last_slow_speed_notify)
        ):
            self._send(
                "Slow Internet Speed",
                f"Current: {result.speed_mbps} Mbps"
                f" (threshold: {self.config.speed_threshold_mbps} Mbps)",
            )
            self.state.last_slow_speed_notify = now

        # High latency warning
        if (
            result.latency_ms is not None
            and result.latency_ms > self.config.latency_threshold_ms
            and self._can_notify(self.state.last_high_latency_notify)
        ):
            self._send(
                "High Latency Detected",
                f"Current: {result.latency_ms} ms"
                f" (threshold: {self.config.latency_threshold_ms} ms)",
            )
            self.state.last_high_latency_notify = now

        # Packet loss warning
        if (
            result.packet_loss_pct is not None
            and result.packet_loss_pct > PACKET_LOSS_THRESHOLD_PCT
            and self._can_notify(self.state.last_packet_loss_notify)
        ):
            self._send(
                "Packet Loss Detected",
                f"Current: {result.packet_loss_pct}% packet loss",
            )
            self.state.last_packet_loss_notify = now

        # Site-specific degradation
        if site_outliers:
            self._process_site_outliers(site_outliers, result, now)

    def _process_site_outliers(
        self,
        site_outliers: dict[str, bool],
        result: CheckResult,
        now: float,
    ) -> None:
        """Handle notifications for site-specific degradation and recovery."""
        site_times = {sr.url: sr.response_time_ms for sr in result.site_results}

        for url, is_degraded in site_outliers.items():
            if is_degraded:
                last = self.state.last_site_degraded_notify.get(url, 0)
                if self._can_notify(last):
                    rt = site_times.get(url)
                    rt_str = f"{rt:.0f}ms" if rt is not None else "N/A"
                    self._send(
                        "Site Degraded",
                        f"{url} response time: {rt_str}",
                    )
                    self.state.last_site_degraded_notify[url] = now
                self.state.degraded_sites.add(url)

            elif url in self.state.degraded_sites:
                # Site was degraded but is now normal -- recovery
                last = self.state.last_site_recovered_notify.get(url, 0)
                if self._can_notify(last):
                    self._send(
                        "Site Recovered",
                        f"{url} response time back to normal",
                    )
                    self.state.last_site_recovered_notify[url] = now
                self.state.degraded_sites.discard(url)
