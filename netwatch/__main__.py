import argparse
import csv
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from . import checks
from .store import Store
from .web import make_server


def monitor(targets, store, interval, once=False):
    last = {}
    with ThreadPoolExecutor(8) as pool:
        while True:
            started = time.monotonic()
            for target, result in zip(targets, pool.map(checks.run, targets)):
                name = target["name"]
                store.add(name, *result)
                status = store.summary(name)["status"]
                if status != last.get(name):
                    print(f"{time.strftime('%H:%M:%S')}  {name}: {status} ({result[2]})", flush=True)
                    last[name] = status
            if once:
                return
            time.sleep(max(0, interval - (time.monotonic() - started)))


def main():
    p = argparse.ArgumentParser(prog="netwatch", description="Small network monitor")
    p.add_argument("--config", default="targets.json")
    p.add_argument("--db", default="netwatch.db")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--once", action="store_true", help="run one round and exit")
    p.add_argument("--export", metavar="FILE", help="write results to CSV and exit")
    args = p.parse_args()
    store = Store(args.db)
    if args.export:
        with open(args.export, "w", newline="", encoding="utf-8") as f:
            store.export(csv.writer(f))
        print("Saved", args.export)
        return
    with open(args.config, encoding="utf-8") as f:
        config = json.load(f)
    targets = config["targets"]
    if not args.once:
        server = make_server(store, [t["name"] for t in targets], args.port)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        print(f"Dashboard: http://127.0.0.1:{args.port}  (Ctrl+C to stop)")
    try:
        monitor(targets, store, config.get("interval_seconds", 5), args.once)
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
