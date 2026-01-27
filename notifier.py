"""Notification handling for Internet Status Checker."""

import time
from dataclasses import dataclass

import rumps

from checker import CheckResult
from config import Config


@dataclass
class NotificationState:
    """Tracks notification state to prevent spam."""

    last_disconnected_notify: float = 0
    last_reconnected_notify: float = 0
    last_slow_speed_notify: float = 0
    last_high_latency_notify: float = 0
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

    def process_result(self, result: CheckResult) -> None:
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
        if result.speed_mbps is not None:
            if result.speed_mbps < self.config.speed_threshold_mbps:
                if self._can_notify(self.state.last_slow_speed_notify):
                    self._send(
                        "Slow Internet Speed",
                        f"Current: {result.speed_mbps} Mbps (threshold: {self.config.speed_threshold_mbps} Mbps)",
                    )
                    self.state.last_slow_speed_notify = now

        # High latency warning
        if result.latency_ms is not None:
            if result.latency_ms > self.config.latency_threshold_ms:
                if self._can_notify(self.state.last_high_latency_notify):
                    self._send(
                        "High Latency Detected",
                        f"Current: {result.latency_ms} ms (threshold: {self.config.latency_threshold_ms} ms)",
                    )
                    self.state.last_high_latency_notify = now
