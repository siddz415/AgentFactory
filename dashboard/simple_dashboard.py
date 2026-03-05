"""
AgentFactory Simple Dashboard.

A lightweight terminal dashboard that polls the API and displays
economy metrics in a human-readable format.

Usage
-----
    python dashboard/simple_dashboard.py [--url http://localhost:8000] [--interval 5]
"""
import argparse
import time
import sys

try:
    import requests
except ImportError:
    requests = None  # type: ignore[assignment]


def _fetch(url: str, path: str) -> dict:
    if requests is None:
        raise RuntimeError("'requests' library is not installed.")
    response = requests.get(f"{url}{path}", timeout=5)
    response.raise_for_status()
    return response.json()


def _clear():
    print("\033[2J\033[H", end="")


def _render(base_url: str):
    try:
        economy = _fetch(base_url, "/economy")
        services_resp = _fetch(base_url, "/services")
    except Exception as exc:
        print(f"[Dashboard] Error fetching data: {exc}")
        return

    services = services_resp.get("services", [])

    _clear()
    print("=" * 60)
    print("           AgentFactory — Economy Dashboard")
    print("=" * 60)
    print(f"  Total Revenue     : ${economy.get('total_revenue', 0):.4f}")
    print(f"  Total Cost        : ${economy.get('total_cost', 0):.4f}")
    print(f"  Total ROI         : ${economy.get('total_roi', 0):.4f}")
    print(f"  Active Services   : {economy.get('active_services', 0)}")
    print(f"  Total Services    : {economy.get('total_services', 0)}")
    print(f"  Total Transactions: {economy.get('total_transactions', 0)}")
    print()
    print("  Active Services:")
    print("  " + "-" * 56)

    if not services:
        print("  (no active services)")
    else:
        # Sort by revenue descending to show most profitable first
        sorted_services = sorted(services, key=lambda s: s.get("revenue", 0), reverse=True)
        for svc in sorted_services:
            roi_str = f"${svc.get('roi', 0):.4f}"
            print(
                f"  [{svc['name'][:28]:<28}]  "
                f"price=${svc['price']:.4f}  "
                f"rev=${svc.get('revenue', 0):.4f}  "
                f"roi={roi_str}  "
                f"uses={svc.get('usage_count', 0)}"
            )

    print()
    print(f"  Last updated: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)


def main():
    parser = argparse.ArgumentParser(description="AgentFactory Terminal Dashboard")
    parser.add_argument("--url", default="http://localhost:8000", help="Base URL of the AgentFactory API")
    parser.add_argument("--interval", type=int, default=5, help="Refresh interval in seconds")
    parser.add_argument("--once", action="store_true", help="Render once and exit (useful for testing)")
    args = parser.parse_args()

    if args.once:
        _render(args.url)
        return

    print(f"Starting dashboard — polling {args.url} every {args.interval}s. Press Ctrl+C to stop.")
    try:
        while True:
            _render(args.url)
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nDashboard stopped.")
        sys.exit(0)


if __name__ == "__main__":
    main()
