"""Small reproducible HTTP load test, never calls an LLM or changes user data."""
import argparse
import concurrent.futures
import json
import math
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default='http://127.0.0.1:8000')
    parser.add_argument('--requests', type=int, default=200)
    parser.add_argument('--concurrency', type=int, default=8)
    parser.add_argument('--p95-ms', type=float, default=1500)
    parser.add_argument('--output', default='test-results/load.json')
    args = parser.parse_args()
    if not 1 <= args.requests <= 10000 or not 1 <= args.concurrency <= 64:
        parser.error('Use 1..10000 requests and 1..64 workers')
    def probe(index):
        start = time.perf_counter()
        try:
            path = '/api/quests' if index % 2 else '/api/health'
            with urllib.request.urlopen(args.url.rstrip('/') + path, timeout=15) as response:
                data = json.load(response)
                ok = response.status == 200 and (isinstance(data, list) if index % 2 else data.get('status') == 'ok')
        except Exception:
            ok = False
        return (time.perf_counter() - start) * 1000, ok
    start = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        rows = list(pool.map(probe, range(args.requests)))
    duration = time.perf_counter() - start
    latency = sorted(row[0] for row in rows)
    result = {'checked_at': datetime.now(timezone.utc).isoformat(), 'requests': args.requests,
              'concurrency': args.concurrency, 'errors': sum(not row[1] for row in rows),
              'duration_seconds': round(duration, 3), 'requests_per_second': round(args.requests / duration, 2),
              'p50_ms': round(latency[math.ceil(len(latency) * .5) - 1], 2),
              'p95_ms': round(latency[math.ceil(len(latency) * .95) - 1], 2),
              'max_ms': round(max(latency), 2), 'p95_budget_ms': args.p95_ms,
              'scope': 'Local read-only health/catalog workload, not capacity certification'}
    result['passed'] = result['errors'] == 0 and result['p95_ms'] <= args.p95_ms
    output = Path(args.output); output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['passed'] else 1)


if __name__ == '__main__':
    main()
