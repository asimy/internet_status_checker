"""Tests for enhanced configuration."""

from pathlib import Path

import yaml

from config import Config


class TestConfigDefaults:
    """Test default configuration values."""

    def test_default_watch_sites_empty(self) -> None:
        config = Config()
        assert config.watch_sites == []

    def test_default_ping_count(self) -> None:
        config = Config()
        assert config.ping_count == 3

    def test_default_baseline_threshold_sigma(self) -> None:
        config = Config()
        assert config.baseline_threshold_sigma == 2.0

    def test_default_baseline_min_samples(self) -> None:
        config = Config()
        assert config.baseline_min_samples == 20

    def test_default_db_path_is_none(self) -> None:
        config = Config()
        assert config.db_path is None


class TestConfigLoad:
    """Test loading config with new fields from YAML."""

    def test_load_watch_sites(self, tmp_path: Path) -> None:
        config_file = tmp_path / "config.yaml"
        config_file.write_text(
            yaml.dump(
                {
                    "watch_sites": [
                        "https://example.com",
                        "https://github.com",
                    ],
                }
            )
        )
        config = Config.load(config_file)
        assert config.watch_sites == ["https://example.com", "https://github.com"]

    def test_load_ping_count(self, tmp_path: Path) -> None:
        config_file = tmp_path / "config.yaml"
        config_file.write_text(yaml.dump({"ping_count": 5}))
        config = Config.load(config_file)
        assert config.ping_count == 5

    def test_load_baseline_threshold_sigma(self, tmp_path: Path) -> None:
        config_file = tmp_path / "config.yaml"
        config_file.write_text(yaml.dump({"baseline_threshold_sigma": 3.0}))
        config = Config.load(config_file)
        assert config.baseline_threshold_sigma == 3.0

    def test_load_baseline_min_samples(self, tmp_path: Path) -> None:
        config_file = tmp_path / "config.yaml"
        config_file.write_text(yaml.dump({"baseline_min_samples": 50}))
        config = Config.load(config_file)
        assert config.baseline_min_samples == 50

    def test_load_preserves_existing_fields(self, tmp_path: Path) -> None:
        config_file = tmp_path / "config.yaml"
        config_file.write_text(
            yaml.dump(
                {
                    "check_interval_seconds": 120,
                    "watch_sites": ["https://example.com"],
                }
            )
        )
        config = Config.load(config_file)
        assert config.check_interval_seconds == 120
        assert config.watch_sites == ["https://example.com"]

    def test_load_missing_file_returns_defaults(self, tmp_path: Path) -> None:
        config_file = tmp_path / "nonexistent.yaml"
        config = Config.load(config_file)
        assert config.watch_sites == []
        assert config.ping_count == 3
