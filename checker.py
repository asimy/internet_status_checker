"""Network connectivity and speed checking logic."""

import re
import socket
import subprocess
import time
from dataclasses import dataclass, field
from urllib.parse import urlparse

import requests

from config import Config


@dataclass
class SiteCheckResult:
    """Result of checking a specific site."""

    url: str
    response_time_ms: float | None = None
    status_code: int | None = None
    dns_time_ms: float | None = None
    error: str | None = None


@dataclass
class CheckResult:
    """Result of a network check."""

    connected: bool
    latency_ms: float | None = None
    speed_mbps: float | None = None
    error: str | None = None
    packet_loss_pct: float | None = None
    dns_resolution_ms: float | None = None
    site_results: list[SiteCheckResult] = field(default_factory=list)


def ping_host(host: str, timeout: int = 5) -> float | None:
    """Ping a host once and return latency in milliseconds, or None on failure."""
    try:
        result = subprocess.run(
            ["ping", "-c", "1", "-t", str(timeout), host],
            capture_output=True,
            text=True,
            timeout=timeout + 1,
        )
        if result.returncode == 0:
            for line in result.stdout.split("\n"):
                if "time=" in line:
                    time_part = line.split("time=")[1]
                    ms_value = float(time_part.split()[0])
                    return ms_value
    except (subprocess.TimeoutExpired, ValueError, IndexError):
        pass
    return None


def ping_host_extended(
    host: str, count: int = 3, timeout: int = 5
) -> tuple[float | None, float | None]:
    """Ping a host multiple times. Returns (avg_latency_ms, packet_loss_pct)."""
    try:
        result = subprocess.run(
            ["ping", "-c", str(count), "-t", str(timeout), host],
            capture_output=True,
            text=True,
            timeout=timeout * count + 2,
        )
        stdout = result.stdout

        # Parse packet loss: "3 packets transmitted, 3 packets received, 0.0% packet loss"
        loss_match = re.search(r"([\d.]+)% packet loss", stdout)
        loss = float(loss_match.group(1)) if loss_match else None

        # Parse average latency from summary line:
        # "round-trip min/avg/max/stddev = 11.8/12.4/13.1/0.5 ms"
        avg_match = re.search(
            r"round-trip\s+min/avg/max/stddev\s*=\s*[\d.]+/([\d.]+)/", stdout
        )
        avg_latency = float(avg_match.group(1)) if avg_match else None

        return avg_latency, loss
    except Exception:
        return None, None


def measure_dns_resolution(hostname: str) -> float | None:
    """Measure DNS resolution time for a hostname. Returns milliseconds or None."""
    try:
        start = time.monotonic()
        socket.getaddrinfo(hostname, 443)
        elapsed = time.monotonic() - start
        return round(elapsed * 1000, 2)
    except OSError:
        return None


def check_connectivity(hosts: list[str]) -> tuple[bool, float | None]:
    """Check connectivity by pinging multiple hosts. Returns (connected, avg_latency_ms)."""
    latencies = []
    for host in hosts:
        latency = ping_host(host)
        if latency is not None:
            latencies.append(latency)

    if latencies:
        return True, sum(latencies) / len(latencies)
    return False, None


def check_connectivity_extended(
    hosts: list[str], ping_count: int = 3
) -> tuple[bool, float | None, float | None]:
    """Check connectivity with packet loss. Returns (connected, avg_latency, avg_loss)."""
    latencies = []
    losses = []
    for host in hosts:
        latency, loss = ping_host_extended(host, count=ping_count)
        if latency is not None:
            latencies.append(latency)
        if loss is not None:
            losses.append(loss)

    connected = len(latencies) > 0
    avg_latency = sum(latencies) / len(latencies) if latencies else None
    avg_loss = sum(losses) / len(losses) if losses else None
    return connected, avg_latency, avg_loss


def check_site(url: str, timeout: int = 15) -> SiteCheckResult:
    """Check a single site's response time, status code, and DNS time."""
    hostname = urlparse(url).hostname
    dns_time = measure_dns_resolution(hostname) if hostname else None

    try:
        response = requests.get(url, timeout=timeout, allow_redirects=True)
        response_time_ms = round(response.elapsed.total_seconds() * 1000, 2)
        return SiteCheckResult(
            url=url,
            response_time_ms=response_time_ms,
            status_code=response.status_code,
            dns_time_ms=dns_time,
        )
    except Exception as e:
        return SiteCheckResult(
            url=url,
            response_time_ms=None,
            status_code=None,
            dns_time_ms=dns_time,
            error=str(e),
        )


def measure_download_speed(url: str, timeout: int = 30) -> float | None:
    """Measure download speed by fetching a test file. Returns Mbps or None."""
    try:
        start_time = time.time()
        response = requests.get(url, timeout=timeout, stream=True)
        response.raise_for_status()

        total_bytes = 0
        for chunk in response.iter_content(chunk_size=8192):
            total_bytes += len(chunk)

        elapsed = time.time() - start_time
        if elapsed > 0:
            speed_mbps = (total_bytes * 8) / (elapsed * 1_000_000)
            return round(speed_mbps, 2)
    except requests.RequestException:
        pass
    return None


def run_check(config: Config) -> CheckResult:
    """Run a full network check and return results."""
    connected, latency, loss = check_connectivity_extended(
        config.test_hosts, config.ping_count
    )

    if not connected:
        return CheckResult(
            connected=False, error="No connectivity to test hosts"
        )

    speed = measure_download_speed(config.test_file_url)

    # DNS resolution against first test host
    dns_time = measure_dns_resolution(config.test_hosts[0])

    # Check watched sites
    site_results = [check_site(url) for url in config.watch_sites]

    return CheckResult(
        connected=True,
        latency_ms=round(latency, 1) if latency else None,
        speed_mbps=speed,
        packet_loss_pct=round(loss, 1) if loss is not None else None,
        dns_resolution_ms=dns_time,
        site_results=site_results,
    )
