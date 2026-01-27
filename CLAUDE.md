# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A macOS menu bar application that monitors internet connectivity and speed. Uses `rumps` for the menu bar interface and native macOS notifications.

## Commands

```bash
# Install dependencies
uv sync

# Run the application
uv run main.py

# Lint and format
uv run ruff check .
uv run ruff format .

# Build standalone .app bundle
uv run pyinstaller InternetStatusChecker.spec --noconfirm
```

## Architecture

The application follows a simple modular design with four components:

- **main.py** - Menu bar UI using `rumps.App`. Manages the status display (colored emoji icons), menu items, and periodic timer. Entry point.
- **checker.py** - Network testing logic. `ping_host()` uses subprocess to ping, `measure_download_speed()` uses requests to download a test file. Returns `CheckResult` dataclass.
- **config.py** - Configuration loading from `~/.config/internet_status_checker/config.yaml` with defaults. `Config` dataclass with `load()` class method.
- **notifier.py** - macOS notifications via `rumps.notification()`. Tracks state to debounce notifications (60s default). `Notifier.process_result()` determines when to send alerts.

## Data Flow

1. Timer triggers `perform_check()` at configured interval
2. `run_check()` pings test hosts, measures download speed
3. `CheckResult` returned to `InternetStatusApp`
4. UI updates title icon (green/yellow/red) and menu items
5. `Notifier.process_result()` sends notifications on state changes

## Key Dependencies

- `rumps` - macOS menu bar framework (status bar, notifications)
- `requests` - HTTP for speed testing
- `pyyaml` - Configuration file parsing

## Build Files

- **pyproject.toml** - Project metadata, dependencies, and uv configuration
- **InternetStatusChecker.spec** - PyInstaller configuration for building standalone .app bundle
