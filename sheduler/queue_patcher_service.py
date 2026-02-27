#!/usr/bin/env python3
import argparse
import json
import math
import subprocess
import time
from datetime import datetime, timedelta

from db_mysql import get_mysql_config_from_env, get_nearest_soc_row
from evaluator import evaluate_queue_scale_from_soc


def parse_iso(ts: str) -> datetime:
    return datetime.fromisoformat(ts)


def dt_to_iso(dt: datetime) -> str:
    return dt.isoformat(sep=" ")


def run_kubectl_patch(queue_name: str, cpu_value: int, namespace: str | None = None):
    patch_obj = {"spec": {"capability": {"cpu": str(cpu_value)}}}
    patch_str = json.dumps(patch_obj)

    cmd = ["kubectl"]
    if namespace:
        cmd += ["-n", namespace]
    cmd += ["patch", "queue", queue_name, "--type=merge", "-p", patch_str]

    subprocess.run(cmd, check=True, text=True, capture_output=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--table", default="vessim_results", help="mysql table name")
    ap.add_argument("--queue", default="test")
    ap.add_argument(
        "--namespace",
        default=None,
        help="volcano queue ist oft cluster-scoped; wenn bei dir namespaced ist, setz das",
    )

    ap.add_argument("--max-cpu", type=int, default=8, help="hard coded max queue cpu")
    ap.add_argument("--start", default="2025-12-01 16:20:10.945210")
    ap.add_argument("--end", default="2025-12-01 17:20:00.945210")
    ap.add_argument("--step-seconds", type=int, default=10)
    ap.add_argument("--no-sleep", action="store_true", help="replay so schnell wie möglich (kein echtes sleep)")

    # wenn deine spalten anders heißen, kannst du die hier setzen
    ap.add_argument("--time-col", default="time_epoch")
    ap.add_argument("--soc-col", default="storage_state_soc")

    args = ap.parse_args()

    cfg = get_mysql_config_from_env()

    start = parse_iso(args.start)
    end = parse_iso(args.end)
    step = timedelta(seconds=args.step_seconds)

    t = start
    last_cpu = None

    while t <= end:
        ts = dt_to_iso(t)

        # db lookup (nearest timestamp)
        row = None
        try:
            row = get_nearest_soc_row(
                cfg=cfg,
                table=args.table,
                timestamp_iso=ts,
                time_col=args.time_col,
                soc_col=args.soc_col,
            )
        except Exception as e:
            # db kaputt -> fallback 1.0
            scale, info = 1.0, {"reason": "db_error", "error": str(e), "request_time": ts}
        else:
            if not row:
                scale, info = 1.0, {"reason": "no_data", "request_time": ts}
            else:
                nearest_time, nearest_epoch, soc = row
                scale, info = evaluate_queue_scale_from_soc(ts, nearest_time, soc)

        cpu = int(math.floor(args.max_cpu * scale))
        if cpu < 0:
            cpu = 0
        if cpu > args.max_cpu:
            cpu = args.max_cpu

        # nur patchen wenn geändert
        if cpu != last_cpu:
            try:
                run_kubectl_patch(args.queue, cpu, args.namespace)
                print(
                    f"[{ts}] patch queue={args.queue} cpu={cpu} "
                    f"(scale={scale}) nearest={info.get('nearest_time')} soc%={info.get('soc_percent')}"
                )
                last_cpu = cpu
            except subprocess.CalledProcessError as e:
                print(f"[{ts}] kubectl patch failed: {e}\nstdout={e.stdout}\nstderr={e.stderr}")
        else:
            print(
                f"[{ts}] no change cpu={cpu} "
                f"(scale={scale}) nearest={info.get('nearest_time')} soc%={info.get('soc_percent')}"
            )

        if not args.no_sleep:
            time.sleep(args.step_seconds)

        t += step


if __name__ == "__main__":
    main()
