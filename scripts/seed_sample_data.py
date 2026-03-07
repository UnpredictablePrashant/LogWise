from __future__ import annotations

import csv
from pathlib import Path

SAMPLE_ROWS = [
    {"raw_log": "2026-03-06 10:12:41 ERROR Database timeout on service auth-service"},
    {"raw_log": "2026-03-06 10:12:43 INFO User login success"},
    {"raw_log": "2026-03-06 10:12:48 WARNING CPU spike on payment-service"},
    {"raw_log": "2026-03-06 10:12:55 ERROR Memory leak detected in cart-service"},
    {"raw_log": "2026-03-06 10:13:01 INFO Health check passed on billing-service"},
]


def main() -> None:
    out = Path("data/sample_logs.csv")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["raw_log"])
        writer.writeheader()
        writer.writerows(SAMPLE_ROWS)
    print(out)


if __name__ == "__main__":
    main()
