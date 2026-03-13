"""Internet Status Checker - macOS menu bar application."""

import subprocess

import rumps

from checker import CheckResult
from config import Config
from orchestrator import CheckOrchestrator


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
        self.orchestrator = CheckOrchestrator(self.config)
        self.last_result: CheckResult | None = None

        # Menu items
        self.status_item = rumps.MenuItem("Status: Checking...")
        self.speed_item = rumps.MenuItem("Speed: --")
        self.latency_item = rumps.MenuItem("Latency: --")
        self.packet_loss_item = rumps.MenuItem("Packet Loss: --")
        self.dns_item = rumps.MenuItem("DNS: --")

        # Site-specific menu items
        self.site_items: dict[str, rumps.MenuItem] = {}
        site_menu_items = []
        for url in self.config.watch_sites:
            item = rumps.MenuItem(f"{url}: --")
            self.site_items[url] = item
            site_menu_items.append(item)

        self.menu = [
            self.status_item,
            self.speed_item,
            self.latency_item,
            self.packet_loss_item,
            self.dns_item,
            None,  # Separator
            *site_menu_items,
            *([] if not site_menu_items else [None]),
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
            self.packet_loss_item.title = "Packet Loss: --"
            self.dns_item.title = "DNS: --"
            for item in self.site_items.values():
                item.title = item.title.split(":")[0] + ": --"
            return

        # Determine status based on thresholds
        is_slow = (
            result.speed_mbps is not None and result.speed_mbps < self.config.speed_threshold_mbps
        )
        is_laggy = (
            result.latency_ms is not None and result.latency_ms > self.config.latency_threshold_ms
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

        loss = result.packet_loss_pct
        self.packet_loss_item.title = (
            f"Packet Loss: {loss}%" if loss is not None else "Packet Loss: --"
        )

        dns = result.dns_resolution_ms
        self.dns_item.title = f"DNS: {dns} ms" if dns is not None else "DNS: --"

        # Update site items
        site_map = {sr.url: sr for sr in result.site_results}
        for url, item in self.site_items.items():
            sr = site_map.get(url)
            if sr and sr.response_time_ms is not None:
                item.title = f"{url}: {sr.response_time_ms} ms"
            elif sr and sr.error:
                item.title = f"{url}: error"
            else:
                item.title = f"{url}: --"

    def perform_check(self) -> None:
        """Run a network check and update display."""
        result = self.orchestrator.perform_check()
        self.last_result = result
        self.update_display(result)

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
            self.config.ensure_config_exists()
            subprocess.run(["open", str(config_path)])


def main() -> None:
    """Entry point for the application."""
    app = InternetStatusApp()
    app.run()


if __name__ == "__main__":
    main()
