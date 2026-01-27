"""Configuration loading and defaults for Internet Status Checker."""

from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class Config:
    """Application configuration."""

    check_interval_seconds: int = 300
    speed_threshold_mbps: float = 10.0
    latency_threshold_ms: float = 100.0
    test_hosts: list[str] = field(default_factory=lambda: ["8.8.8.8", "1.1.1.1"])
    test_file_url: str = "https://speed.cloudflare.com/__down?bytes=1000000"

    @classmethod
    def get_config_path(cls) -> Path:
        """Return the path to the user's config file."""
        return Path.home() / ".config" / "internet_status_checker" / "config.yaml"

    @classmethod
    def load(cls) -> "Config":
        """Load configuration from file, falling back to defaults."""
        config_path = cls.get_config_path()

        if not config_path.exists():
            return cls()

        with open(config_path) as f:
            data = yaml.safe_load(f) or {}

        return cls(
            check_interval_seconds=data.get("check_interval_seconds", 300),
            speed_threshold_mbps=data.get("speed_threshold_mbps", 10.0),
            latency_threshold_ms=data.get("latency_threshold_ms", 100.0),
            test_hosts=data.get("test_hosts", ["8.8.8.8", "1.1.1.1"]),
            test_file_url=data.get(
                "test_file_url", "https://speed.cloudflare.com/__down?bytes=1000000"
            ),
        )

    def ensure_config_exists(self) -> None:
        """Create config directory and file if they don't exist."""
        config_path = self.get_config_path()
        config_path.parent.mkdir(parents=True, exist_ok=True)

        if not config_path.exists():
            example_path = Path(__file__).parent / "config.yaml"
            if example_path.exists():
                config_path.write_text(example_path.read_text())
