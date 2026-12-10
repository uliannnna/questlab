"""Bounded, process-local aggregate metrics: no URLs, users, payloads or secrets."""
import threading
from collections import Counter


class Metrics:
    def __init__(self):
        self.lock = threading.Lock()
        self.requests = Counter()
        self.seconds = 0.0
        self.count = 0

    def observe(self, status, seconds):
        with self.lock:
            self.requests[f'{status // 100}xx'] += 1
            self.seconds += seconds
            self.count += 1

    def render(self):
        with self.lock:
            lines = ['# HELP questlab_http_requests_total Completed HTTP requests.',
                     '# TYPE questlab_http_requests_total counter']
            for status, value in sorted(self.requests.items()):
                lines.append(f'questlab_http_requests_total{{status_class="{status}"}} {value}')
            lines += ['# HELP questlab_http_request_duration_seconds Request duration.',
                      '# TYPE questlab_http_request_duration_seconds summary',
                      f'questlab_http_request_duration_seconds_sum {self.seconds:.6f}',
                      f'questlab_http_request_duration_seconds_count {self.count}']
            return '\n'.join(lines) + '\n'
