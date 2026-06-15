"""
Monitoring & Alerting - 监控告警模块

Features:
- 请求量监控
- 错误率监控
- LLM API 调用监控
- 内存/CPU 监控
- 微信/钉钉告警（可选）
"""

import json
import logging
import os
import time
from collections import deque
from datetime import datetime
from threading import Lock

logger = logging.getLogger("bookbot.monitor")


class MetricsCollector:
    """Collects metrics for monitoring."""

    def __init__(self, window_size: int = 3600):
        self.window_size = window_size
        self.requests = deque(maxlen=10000)  # (timestamp, latency_ms, success)
        self.errors = deque(maxlen=10000)    # (timestamp, error_type)
        self.llm_calls = deque(maxlen=5000)  # (timestamp, latency_ms)
        self.lock = Lock()

    def record_request(self, latency_ms: int, success: bool = True):
        """Record a request."""
        with self.lock:
            self.requests.append((time.time(), latency_ms, success))

    def record_error(self, error_type: str):
        """Record an error."""
        with self.lock:
            self.errors.append((time.time(), error_type))

    def record_llm_call(self, latency_ms: int):
        """Record an LLM API call."""
        with self.lock:
            self.llm_calls.append((time.time(), latency_ms))

    def get_stats(self, window_seconds: int = 60) -> dict:
        """Get stats for the last N seconds."""
        now = time.time()
        cutoff = now - window_seconds

        # Filter recent requests
        recent_requests = [(t, l, s) for t, l, s in self.requests if t > cutoff]
        recent_errors = [(t, e) for t, e in self.errors if t > cutoff]
        recent_llm = [(t, l) for t, l in self.llm_calls if t > cutoff]

        total_req = len(recent_requests)
        if total_req == 0:
            return {
                "total_requests": 0,
                "success_rate": 0.0,
                "avg_latency_ms": 0,
                "error_count": len(recent_errors),
                "error_rate": 0.0,
                "llm_calls": len(recent_llm),
                "llm_avg_latency_ms": 0,
            }

        success_count = sum(1 for _, _, s in recent_requests if s)
        latencies = [l for _, l, _ in recent_requests]

        return {
            "total_requests": total_req,
            "success_rate": success_count / total_req * 100,
            "avg_latency_ms": sum(latencies) / len(latencies) if latencies else 0,
            "error_count": len(recent_errors),
            "error_rate": len(recent_errors) / total_req * 100 if total_req > 0 else 0,
            "llm_calls": len(recent_llm),
            "llm_avg_latency_ms": sum(l for _, l in recent_llm) / len(recent_llm) if recent_llm else 0,
        }

    def get_health(self) -> dict:
        """Get health status."""
        stats = self.get_stats(window_seconds=300)  # Last 5 minutes

        health = "healthy"
        if stats["error_rate"] > 10:
            health = "degraded"
        if stats["error_rate"] > 50:
            health = "critical"

        return {
            "status": health,
            "timestamp": datetime.now().isoformat(),
            "stats": stats
        }


class AlertManager:
    """Sends alerts when thresholds are exceeded."""

    def __init__(self):
        self.webhook_url = os.getenv("ALERT_WEBHOOK_URL", "")
        self.enabled = bool(self.webhook_url)
        self.last_alert = {}  # type -> timestamp
        self.cooldown = 300  # 5 minutes between same alerts

    def check_and_alert(self, metrics: dict):
        """Check metrics and send alerts if needed."""
        error_rate = metrics.get("error_rate", 0)
        avg_latency = metrics.get("avg_latency_ms", 0)

        if error_rate > 20:
            self._send_alert("high_error_rate",
                f"错误率过高: {error_rate:.1f}% (阈值: 20%)")

        if avg_latency > 5000:
            self._send_alert("high_latency",
                f"平均延迟过高: {avg_latency:.0f}ms (阈值: 5000ms)")

    def _send_alert(self, alert_type: str, message: str):
        """Send alert via webhook."""
        now = time.time()
        if alert_type in self.last_alert:
            if now - self.last_alert[alert_type] < self.cooldown:
                return

        self.last_alert[alert_type] = now
        logger.warning(f"ALERT [{alert_type}]: {message}")

        if not self.enabled:
            return

        try:
            import requests
            payload = {
                "text": f"🚨 Bookbot Alert\n{message}\nTime: {datetime.now().isoformat()}"
            }
            requests.post(self.webhook_url, json=payload, timeout=10)
        except Exception as e:
            logger.error(f"Failed to send alert: {e}")


# Global instances
metrics = MetricsCollector()
alerts = AlertManager()
