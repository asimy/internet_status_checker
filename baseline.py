"""Adaptive baseline computation and outlier detection for site response times."""

import math

from history import HistoryDB


class BaselineAnalyzer:
    """Computes and manages response time baselines for watched sites."""

    def __init__(
        self,
        db: HistoryDB,
        min_samples: int = 20,
        threshold_sigma: float = 2.0,
    ):
        self.db = db
        self.min_samples = min_samples
        self.threshold_sigma = threshold_sigma

    def compute_baseline(self, url: str) -> dict | None:
        """Compute mean and stddev from healthy (status='ok') checks.

        Returns dict with mean_ms, stddev_ms, sample_count or None if
        insufficient data.
        """
        cursor = self.db._conn.execute(
            """SELECT sc.response_time_ms
               FROM site_checks sc
               JOIN checks c ON sc.check_id = c.id
               WHERE sc.url = ? AND c.status = 'ok'
                 AND sc.error IS NULL AND sc.response_time_ms IS NOT NULL
               ORDER BY sc.timestamp DESC""",
            (url,),
        )
        values = [row[0] for row in cursor.fetchall()]

        if len(values) < self.min_samples:
            return None

        mean = sum(values) / len(values)
        variance = sum((v - mean) ** 2 for v in values) / len(values)
        stddev = math.sqrt(variance)

        return {
            "mean_ms": round(mean, 2),
            "stddev_ms": round(stddev, 2),
            "sample_count": len(values),
        }

    def is_outlier(self, url: str, response_time_ms: float) -> bool | None:
        """Determine if a response time is an outlier for a given URL.

        Returns True if outlier, False if normal, None if no baseline exists.
        """
        baseline = self.db.get_site_baseline(url)
        if baseline is None:
            return None

        mean = baseline["mean_ms"]
        stddev = baseline["stddev_ms"]

        # When stddev is 0, use 10% of the mean as a minimum threshold
        threshold = mean + mean * 0.1 if stddev == 0 else mean + self.threshold_sigma * stddev

        return response_time_ms > threshold

    def update_all_baselines(self, urls: list[str]) -> None:
        """Recompute and store baselines for all given URLs."""
        for url in urls:
            result = self.compute_baseline(url)
            if result is not None:
                self.db.update_site_baseline(
                    url=url,
                    mean_ms=result["mean_ms"],
                    stddev_ms=result["stddev_ms"],
                    sample_count=result["sample_count"],
                )
