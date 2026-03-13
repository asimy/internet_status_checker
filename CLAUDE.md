# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A macOS menu bar application that monitors internet connectivity, speed, and site-specific response times. Uses `rumps` for the menu bar interface, SQLite for history, and adaptive baselines for outlier detection.

## Commands

```bash
# Install dependencies
uv sync

# Run the application
uv run main.py

# Run tests
uv run pytest

# Lint and format
uv run ruff check .
uv run ruff format .

# Install dashboard dependencies and launch
uv sync --group dashboard
uv run marimo edit dashboard.py

# Build standalone .app bundle
uv run pyinstaller InternetStatusChecker.spec --noconfirm
```

## Architecture

- **main.py** - Menu bar UI using `rumps.App`. Displays status icon, latency, speed, packet loss, DNS time, and per-site response times. Delegates to `CheckOrchestrator`.
- **orchestrator.py** - Coordinates the check-record-analyze-notify pipeline. Calls `run_check()`, records to DB, computes site outliers via `BaselineAnalyzer`, triggers notifications, and periodically updates baselines.
- **checker.py** - Network testing. `ping_host_extended()` measures latency and packet loss. `measure_dns_resolution()` times DNS lookups. `check_site()` measures per-site HTTP response time. `measure_download_speed()` downloads a test file. Returns `CheckResult` with `SiteCheckResult` list.
- **config.py** - Configuration from `~/.config/internet_status_checker/config.yaml`. Includes `watch_sites`, `ping_count`, `baseline_threshold_sigma`, `baseline_min_samples`, and `db_path`.
- **notifier.py** - macOS notifications via `rumps.notification()`. Debounced alerts for disconnect/reconnect, slow speed, high latency, packet loss, site degradation, and site recovery.
- **history.py** - SQLite storage. Tables: `checks` (overall results), `site_checks` (per-site results), `site_baselines` (computed baselines). Default DB at `~/.local/share/internet_status_checker/history.db`.
- **baseline.py** - Adaptive baseline computation. Computes mean/stddev from healthy ("ok" status) site checks. Detects outliers using configurable sigma threshold. Handles zero-stddev with 10% minimum threshold.
- **dashboard.py** - Marimo notebook for visualization. Time series for latency/speed/loss/DNS, per-site response times with baseline thresholds, hour-of-day/day-of-week degradation heatmaps.

## Data Flow

1. Timer triggers `CheckOrchestrator.perform_check()` at configured interval
2. `run_check()` pings hosts (with packet loss), measures DNS, download speed, and site response times
3. Results recorded to SQLite via `HistoryDB`
4. `BaselineAnalyzer` checks site response times against stored baselines
5. UI updates title icon (green/yellow/red) and all menu items
6. `Notifier.process_result()` sends notifications on state changes and site degradation

## Key Dependencies

- `rumps` - macOS menu bar framework (status bar, notifications)
- `requests` - HTTP for speed and site testing
- `pyyaml` - Configuration file parsing

Optional (dashboard group):
- `marimo` - Interactive notebook for dashboard
- `plotly` - Visualization
- `pandas` - Data manipulation

## Build Files

- **pyproject.toml** - Project metadata, dependencies, and uv configuration
- **InternetStatusChecker.spec** - PyInstaller configuration for building standalone .app bundle
