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
- Python 3.10+

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/asimy/internet_status_checker.git
   cd internet_status_checker
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the application:
   ```bash
   python main.py
   ```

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

To start the app automatically when you log in:

1. Open **System Preferences** > **Users & Groups**
2. Select your user and click **Login Items**
3. Click **+** and navigate to the app or create a wrapper script

Alternatively, create a Launch Agent. Save this as `~/Library/LaunchAgents/com.asimy.internetstatuschecker.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.asimy.internetstatuschecker</string>
    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/python3</string>
        <string>/path/to/internet_status_checker/main.py</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <false/>
</dict>
</plist>
```

Then load it:
```bash
launchctl load ~/Library/LaunchAgents/com.asimy.internetstatuschecker.plist
```

## License

MIT License - see [LICENSE](LICENSE) for details.
