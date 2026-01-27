# Internet Status Checker

A macOS menu bar application that monitors internet connectivity and speed with configurable thresholds and native notifications.

## Features

- **Menu bar status indicator** - Color-coded icon shows connection health at a glance
  - 🟢 Green: Connected and healthy
  - 🟡 Yellow: Degraded (slow speed or high latency)
  - 🔴 Red: Disconnected
- **Connectivity monitoring** - Pings multiple reliable hosts (Google DNS, Cloudflare)
- **Speed measurement** - Measures download throughput using Cloudflare's speed test CDN
- **Native notifications** - Alerts when connection drops, restores, or degrades
- **Configurable thresholds** - Set your own speed and latency thresholds
- **Lightweight** - Minimal resource usage with configurable check intervals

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

test_file_url: "https://speed.cloudflare.com/__down?bytes=1000000"
```

### Configuration Options

| Option | Description | Default |
|--------|-------------|---------|
| `check_interval_seconds` | Time between automatic checks | 300 |
| `speed_threshold_mbps` | Minimum acceptable download speed | 10 |
| `latency_threshold_ms` | Maximum acceptable ping latency | 100 |
| `test_hosts` | Hosts to ping for connectivity check | 8.8.8.8, 1.1.1.1 |
| `test_file_url` | URL for download speed test | Cloudflare 1MB test file |

## Usage

Once running, the app appears in your menu bar. Click the icon to see:

- Current connection status
- Download speed (Mbps)
- Latency (ms)
- **Check Now** - Trigger an immediate check
- **Open Config** - Edit the configuration file
- **Quit** - Exit the application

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

To build a standalone `.app` bundle for distribution:

```bash
# Install build dependencies
uv sync

# Build the app
uv run pyinstaller InternetStatusChecker.spec --noconfirm

# The app will be in dist/Internet Status Checker.app
```

The resulting app is about 26MB and includes all dependencies. You can copy it to `/Applications` or distribute it as a zip file.

## Development

```bash
# Install dependencies (including dev tools)
uv sync

# Run the app
uv run main.py

# Lint
uv run ruff check .

# Format
uv run ruff format .
```

## License

MIT License - see [LICENSE](LICENSE) for details.
