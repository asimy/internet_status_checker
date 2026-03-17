# Internet Status Checker

A macOS menu bar application that monitors internet connectivity, speed, and site-specific response times with configurable thresholds, adaptive baseline detection, and native notifications. Stores history in SQLite and includes a dashboard for visualizing temporal patterns.

## Features

- **Menu bar status indicator** - Color-coded icon shows connection health at a glance
  - 🟢 Green: Connected and healthy
  - 🟡 Yellow: Degraded (slow speed or high latency)
  - 🔴 Red: Disconnected
- **Connectivity monitoring** - Pings multiple reliable hosts with packet loss measurement
- **Speed measurement** - Measures download throughput using Cloudflare's speed test CDN
- **DNS resolution timing** - Tracks how long DNS lookups take
- **Site-specific monitoring** - Tracks response times for a configurable list of URLs
- **Adaptive baselines** - Learns normal response times per site and alerts on statistical outliers (mean + N*stddev from healthy samples)
- **Native notifications** - Alerts for disconnect/reconnect, slow speed, high latency, packet loss, site degradation, and site recovery, all with debouncing
- **SQLite history** - Stores all check results for trend analysis
- **Interactive dashboard** - Marimo notebook with time series, per-site response charts, baseline threshold lines, and day-of-week/hour-of-day degradation heatmaps
- **Configurable** - Thresholds, check intervals, watched sites, baseline sensitivity, and database location

## Requirements

- macOS 10.10 or later
- Python 3.10+ (for development only; not needed for .app bundle)

## Installation

### Option 1: Download the App (Recommended for Users)

1. Download the latest `Internet Status Checker.app` from the [Releases](https://github.com/asimy/internet_status_checker/releases) page
2. Move it to your Applications folder
3. Double-click to run

On first launch, macOS may block the app. Right-click the app and select "Open" to bypass Gatekeeper.

### Option 2: Run from Source (For Developers)

This project uses [uv](https://docs.astral.sh/uv/) for dependency management.

1. Install uv (if not already installed):
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

2. Clone the repository:
   ```bash
   git clone https://github.com/asimy/internet_status_checker.git
   cd internet_status_checker
   ```

3. Run the application:
   ```bash
   uv run main.py
   ```

   This automatically creates a virtual environment and installs dependencies on first run.

## Configuration

On first run, a configuration file is created at `~/.config/internet_status_checker/config.yaml`.

Default configuration:

```yaml
check_interval_seconds: 300    # Check every 5 minutes
speed_threshold_mbps: 10       # Warn if speed drops below 10 Mbps
latency_threshold_ms: 100      # Warn if latency exceeds 100 ms

test_hosts:
  - 8.8.8.8                    # Google DNS
  - 1.1.1.1                    # Cloudflare DNS

# Cloudflare's speed test endpoint (1MB file)
test_file_url: "https://speed.cloudflare.com/__down?bytes=1000000"

# Number of pings per check (for packet loss measurement)
ping_count: 3

# Sites to monitor for response time degradation
# watch_sites:
#   - https://github.com
#   - https://example.com

# Baseline outlier detection: flag response times beyond N standard deviations
baseline_threshold_sigma: 2.0

# Minimum samples required before computing a baseline
baseline_min_samples: 20

# Database path (defaults to ~/.local/share/internet_status_checker/history.db)
# db_path: /path/to/custom/history.db
```

### Configuration Options

| Option | Description | Default |
|--------|-------------|---------|
| `check_interval_seconds` | Time between automatic checks | 300 |
| `speed_threshold_mbps` | Minimum acceptable download speed | 10 |
| `latency_threshold_ms` | Maximum acceptable ping latency | 100 |
| `test_hosts` | Hosts to ping for connectivity check | 8.8.8.8, 1.1.1.1 |
| `test_file_url` | URL for download speed test | Cloudflare 1MB test file |
| `ping_count` | Number of pings per check (for packet loss) | 3 |
| `watch_sites` | URLs to monitor for response time degradation | [] |
| `baseline_threshold_sigma` | Standard deviations above mean to flag as outlier | 2.0 |
| `baseline_min_samples` | Minimum healthy samples before computing a baseline | 20 |
| `db_path` | Path to SQLite history database | ~/.local/share/internet_status_checker/history.db |

## Usage

Once running, the app appears in your menu bar. Click the icon to see:

- Current connection status
- Download speed (Mbps)
- Latency (ms)
- Packet loss (%)
- DNS resolution time (ms)
- Per-site response times (if `watch_sites` configured)
- **Check Now** - Trigger an immediate check
- **Open Config** - Edit the configuration file
- **Quit** - Exit the application

## Dashboard

An interactive dashboard is available for analyzing historical data. It requires additional dependencies:

```bash
uv sync --group dashboard
uv run marimo edit dashboard.py
```

The dashboard shows:

- **Latency, speed, and packet loss** over time
- **DNS resolution time** trends
- **Per-site response times** with baseline mean and threshold lines
- **Degradation heatmap** by hour of day and day of week (overall and per-site)
- **Current baselines** table

## Running at Login

### For the .app Bundle

1. Open **System Settings** > **General** > **Login Items**
2. Click **+** under "Open at Login"
3. Select `Internet Status Checker.app` from your Applications folder

### For Development (uv)

Create a Launch Agent. Save this as `~/Library/LaunchAgents/net.koansolutions.internetstatuschecker.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>net.koansolutions.internetstatuschecker</string>
    <key>ProgramArguments</key>
    <array>
        <string>/Users/YOUR_USERNAME/.local/bin/uv</string>
        <string>run</string>
        <string>--project</string>
        <string>/path/to/internet_status_checker</string>
        <string>main.py</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>WorkingDirectory</key>
    <string>/path/to/internet_status_checker</string>
    <key>StandardOutPath</key>
    <string>/tmp/internetstatuschecker.log</string>
    <key>StandardErrorPath</key>
    <string>/tmp/internetstatuschecker.err</string>
</dict>
</plist>
```

Replace `/Users/YOUR_USERNAME` and `/path/to/internet_status_checker` with your actual paths, then load it:

```bash
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.koansolutions.internetstatuschecker.plist
```

## Building the App Bundle

To build a standalone `.app` bundle locally:

```bash
uv sync
uv run pyinstaller InternetStatusChecker.spec --noconfirm
# The app will be in dist/Internet Status Checker.app
```

You can copy it to `/Applications` or distribute it as a zip file.

## Releasing

A GitHub Actions workflow automates building and publishing releases. To create a release:

1. Update the version in `pyproject.toml`
2. Commit the change
3. Tag and push:
   ```bash
   git tag v1.1.0
   git push origin main --tags
   ```

The workflow (`.github/workflows/release.yml`) will:

1. Run lint and tests on a macOS runner
2. Build the `.app` bundle with PyInstaller (version injected from the tag)
3. Zip the bundle as `InternetStatusChecker-<version>-macos.zip`
4. Create a GitHub Release with auto-generated release notes and the zip attached

The release will appear on the [Releases](https://github.com/asimy/internet_status_checker/releases) page with the built artifact ready for download.

## Development

A Makefile wraps common tasks. Run `make help` for a full list.

```bash
make install           # Install dependencies
make run               # Run the menu bar app
make test              # Run tests
make lint              # Run linter
make format            # Format code
make check             # Run lint and tests
make build             # Build standalone .app bundle
make build-zip         # Build and zip for distribution
make install-app       # Build and copy to /Applications
make dashboard         # Launch the interactive dashboard
make clean             # Remove build artifacts
```

All targets use `uv` underneath, so you can also call `uv run ...` directly if you prefer.

## License

MIT License - see [LICENSE](LICENSE) for details.
