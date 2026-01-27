"""Network connectivity and speed checking logic."""

import subprocess
import time
from dataclasses import dataclass

import requests

from config import Config


@dataclass
class CheckResult:
    """Result of a network check."""

    connected: bool
    latency_ms: float | None = None
    speed_mbps: float | None = None
    error: str | None = None


def ping_host(host: str, timeout: int = 5) -> float | None:
    """
    Ping a host and return latency in milliseconds.

    Returns None if ping fails.
    """
    try:
        result = subprocess.run(
            ["ping", "-c", "1", "-t", str(timeout), host],
            capture_output=True,
            text=True,
            timeout=timeout + 1,
        )
        if result.returncode == 0:
            # Parse ping output for time
            # Example: "64 bytes from 8.8.8.8: icmp_seq=0 ttl=117 time=12.3 ms"
            for line in result.stdout.split("\n"):
                if "time=" in line:
                    time_part = line.split("time=")[1]
                    ms_value = float(time_part.split()[0])
                    return ms_value
    except (subprocess.TimeoutExpired, ValueError, IndexError):
        pass
    return None


def check_connectivity(hosts: list[str]) -> tuple[bool, float | None]:
    """
    Check connectivity by pinging multiple hosts.

    Returns (connected, average_latency_ms).
    """
    latencies = []
    for host in hosts:
        latency = ping_host(host)
        if latency is not None:
            latencies.append(latency)

    if latencies:
        return True, sum(latencies) / len(latencies)
    return False, None


def measure_download_speed(url: str, timeout: int = 30) -> float | None:
    """
    Measure download speed by fetching a test file.

    Returns speed in Mbps, or None on failure.
    """
    try:
        start_time = time.time()
        response = requests.get(url, timeout=timeout, stream=True)
        response.raise_for_status()

        total_bytes = 0
        for chunk in response.iter_content(chunk_size=8192):
            total_bytes += len(chunk)

        elapsed = time.time() - start_time
        if elapsed > 0:
            # Convert bytes/second to Mbps (megabits per second)
            speed_mbps = (total_bytes * 8) / (elapsed * 1_000_000)
            return round(speed_mbps, 2)
    except requests.RequestException:
        pass
    return None


def run_check(config: Config) -> CheckResult:
    """Run a full network check and return results."""
    connected, latency = check_connectivity(config.test_hosts)

    if not connected:
        return CheckResult(connected=False, error="No connectivity to test hosts")

    speed = measure_download_speed(config.test_file_url)

    return CheckResult(
        connected=True,
        latency_ms=round(latency, 1) if latency else None,
        speed_mbps=speed,
    )
