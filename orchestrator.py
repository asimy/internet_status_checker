"""Orchestrates the check-record-analyze-notify pipeline."""

from baseline import BaselineAnalyzer
from checker import CheckResult, run_check
from config import Config
from history import HistoryDB
from notifier import Notifier

# Recompute baselines every N checks
BASELINE_UPDATE_INTERVAL = 10


class CheckOrchestrator:
    """Coordinates running checks, storing history, analyzing, and notifying."""

    def __init__(self, config: Config):
        self.config = config
        self.db = HistoryDB(config.db_path)
        self.notifier = Notifier(config)
        self.analyzer = BaselineAnalyzer(
            self.db,
            min_samples=config.baseline_min_samples,
            threshold_sigma=config.baseline_threshold_sigma,
        )
        self._check_count = 0

    def _determine_status(self, result: CheckResult) -> str:
        """Determine overall status string from a check result."""
        if not result.connected:
            return "down"

        is_slow = (
            result.speed_mbps is not None
            and result.speed_mbps < self.config.speed_threshold_mbps
        )
        is_laggy = (
            result.latency_ms is not None
            and result.latency_ms > self.config.latency_threshold_ms
        )
        if is_slow or is_laggy:
            return "degraded"
        return "ok"

    def perform_check(self) -> CheckResult:
        """Run a check, record it, analyze sites, and notify."""
        result = run_check(self.config)
        status = self._determine_status(result)

        # Record to DB
        check_id = self.db.record_check(
            connected=result.connected,
            latency_ms=result.latency_ms,
            speed_mbps=result.speed_mbps,
            packet_loss_pct=result.packet_loss_pct,
            dns_resolution_ms=result.dns_resolution_ms,
            status=status,
        )

        # Record site checks
        for sr in result.site_results:
            self.db.record_site_check(
                check_id=check_id,
                url=sr.url,
                response_time_ms=sr.response_time_ms,
                status_code=sr.status_code,
                dns_time_ms=sr.dns_time_ms,
                error=sr.error,
            )

        # Compute site outliers
        site_outliers = {}
        for sr in result.site_results:
            if sr.response_time_ms is not None:
                outlier = self.analyzer.is_outlier(sr.url, sr.response_time_ms)
                if outlier is not None:
                    site_outliers[sr.url] = outlier

        # Notify
        self.notifier.process_result(result, site_outliers=site_outliers)

        # Periodically update baselines
        self._check_count += 1
        if self._check_count % BASELINE_UPDATE_INTERVAL == 0:
            self.analyzer.update_all_baselines(self.config.watch_sites)

        # Also update baselines if any site lacks one
        for url in self.config.watch_sites:
            if self.db.get_site_baseline(url) is None:
                self.analyzer.update_all_baselines(self.config.watch_sites)
                break

        return result

    def close(self) -> None:
        """Close the database connection."""
        self.db.close()
