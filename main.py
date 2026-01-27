"""Internet Status Checker - macOS menu bar application."""

import subprocess

import rumps

from checker import CheckResult, run_check
from config import Config
from notifier import Notifier


class InternetStatusApp(rumps.App):
    """Menu bar application for monitoring internet status."""

    # Status icons using colored emoji circles
    TITLE_OK = "🟢"
    TITLE_SLOW = "🟡"
    TITLE_DOWN = "🔴"

    def __init__(self):
        super().__init__(name="Internet Status", title=self.TITLE_OK)
        self.config = Config.load()
        self.config.ensure_config_exists()
        self.notifier = Notifier(self.config)
        self.last_result: CheckResult | None = None

        # Menu items
        self.status_item = rumps.MenuItem("Status: Checking...")
        self.speed_item = rumps.MenuItem("Speed: --")
        self.latency_item = rumps.MenuItem("Latency: --")

        self.menu = [
            self.status_item,
            self.speed_item,
            self.latency_item,
            None,  # Separator
            rumps.MenuItem("Check Now", callback=self.check_now),
            rumps.MenuItem("Open Config", callback=self.open_config),
            None,  # Separator
        ]

        # Start periodic timer
        self.timer = rumps.Timer(self.periodic_check, self.config.check_interval_seconds)
        self.timer.start()

        # Run initial check
        self.check_now(None)

    def update_display(self, result: CheckResult) -> None:
        """Update menu bar display based on check result."""
        if not result.connected:
            self.title = self.TITLE_DOWN
            self.status_item.title = "Status: Disconnected"
            self.speed_item.title = "Speed: --"
            self.latency_item.title = "Latency: --"
            return

        # Determine status based on thresholds
        is_slow = (
            result.speed_mbps is not None
            and result.speed_mbps < self.config.speed_threshold_mbps
        )
        is_laggy = (
            result.latency_ms is not None
            and result.latency_ms > self.config.latency_threshold_ms
        )

        if is_slow or is_laggy:
            self.title = self.TITLE_SLOW
            status = "Degraded"
        else:
            self.title = self.TITLE_OK
            status = "Connected"

        self.status_item.title = f"Status: {status}"
        self.speed_item.title = f"Speed: {result.speed_mbps or '--'} Mbps"
        self.latency_item.title = f"Latency: {result.latency_ms or '--'} ms"

    def perform_check(self) -> None:
        """Run a network check and update display."""
        result = run_check(self.config)
        self.last_result = result
        self.update_display(result)
        self.notifier.process_result(result)

    @rumps.clicked("Check Now")
    def check_now(self, _) -> None:
        """Manual check triggered from menu."""
        self.status_item.title = "Status: Checking..."
        self.perform_check()

    def periodic_check(self, _) -> None:
        """Periodic check triggered by timer."""
        self.perform_check()

    @rumps.clicked("Open Config")
    def open_config(self, _) -> None:
        """Open config file in default editor."""
        config_path = Config.get_config_path()
        if config_path.exists():
            subprocess.run(["open", str(config_path)])
        else:
            # Create config first, then open
            self.config.ensure_config_exists()
            subprocess.run(["open", str(config_path)])


def main() -> None:
    """Entry point for the application."""
    app = InternetStatusApp()
    app.run()


if __name__ == "__main__":
    main()
