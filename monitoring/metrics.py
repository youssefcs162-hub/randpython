import time
from collections import deque
from threading import Lock
from typing import Dict


class MetricsCollector:
    def __init__(self):
        self._lock = Lock()
        self.total_requests: int = 0
        self.error_count: int = 0
        self._response_times: deque = deque(maxlen=1000)
        self._start_time: float = time.time()

    def record_request(self, duration_ms: float, is_error: bool = False):
        with self._lock:
            self.total_requests += 1
            self._response_times.append(duration_ms)
            if is_error:
                self.error_count += 1

    def get_stats(self) -> Dict:
        with self._lock:
            times = list(self._response_times)
            avg = round(sum(times) / len(times), 2) if times else 0
            p95 = sorted(times)[int(len(times) * 0.95)] if times else 0
            uptime_seconds = round(time.time() - self._start_time, 1)
            success = self.total_requests - self.error_count
            success_rate = (
                round(success / self.total_requests * 100, 2)
                if self.total_requests
                else 100.0
            )
            return {
                "total_requests": self.total_requests,
                "error_count": self.error_count,
                "success_rate_percent": success_rate,
                "average_response_time_ms": avg,
                "p95_response_time_ms": round(p95, 2),
                "uptime_seconds": uptime_seconds,
            }


metrics = MetricsCollector()
