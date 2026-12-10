import json
import logging
import threading
import time
from collections import defaultdict, deque
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

request_id_ctx: ContextVar[str | None] = ContextVar("request_id", default=None)


class StructuredJsonFormatter(logging.Formatter):
    """Formats log records as single-line JSON with request correlation ID."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        req_id = request_id_ctx.get()
        if req_id:
            payload["request_id"] = req_id
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def configure_logging(level: str = "INFO") -> None:
    """Configure root logger with structured JSON formatting once."""
    root = logging.getLogger("questarena")
    if root.handlers:
        return
    handler = logging.StreamHandler()
    handler.setFormatter(StructuredJsonFormatter())
    root.addHandler(handler)
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    root.propagate = False


def get_logger(name: str) -> logging.Logger:
    """Return a namespaced QuestArena logger."""
    return logging.getLogger(f"questarena.{name}")


class MetricsCollector:
    """Thread-safe in-memory rolling HTTP request telemetry collector."""

    def __init__(self, max_samples_per_route: int = 500) -> None:
        self._started_at = time.time()
        self._lock = threading.Lock()
        self._max_samples = max_samples_per_route
        self._counts: dict[str, int] = defaultdict(int)
        self._errors: dict[str, int] = defaultdict(int)
        self._latencies: dict[str, deque[float]] = defaultdict(
            lambda: deque(maxlen=self._max_samples)
        )

    def record(self, method: str, path: str, status_code: int, duration_ms: float) -> None:
        route_key = f"{method.upper()} {path}"
        with self._lock:
            self._counts[route_key] += 1
            if status_code >= 400:
                self._errors[route_key] += 1
            self._latencies[route_key].append(duration_ms)

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            total_requests = sum(self._counts.values())
            total_errors = sum(self._errors.values())
            routes: dict[str, dict[str, Any]] = {}
            for key, count in sorted(self._counts.items()):
                samples = sorted(self._latencies[key])
                n = len(samples)
                p50 = samples[n // 2] if n else 0.0
                p95 = samples[min(n - 1, int(n * 0.95))] if n else 0.0
                avg = round(sum(samples) / n, 2) if n else 0.0
                routes[key] = {
                    "count": count,
                    "errors": self._errors[key],
                    "avg_ms": avg,
                    "p50_ms": round(p50, 2),
                    "p95_ms": round(p95, 2),
                }
            return {
                "uptime_seconds": round(time.time() - self._started_at, 2),
                "total_requests": total_requests,
                "total_errors": total_errors,
                "error_rate": round(total_errors / total_requests, 4) if total_requests else 0.0,
                "routes": routes,
            }


metrics_collector = MetricsCollector()
