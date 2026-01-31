#!/usr/bin/env python3
import argparse
import json
import math
import subprocess
import time
from datetime import datetime, timedelta

from evaluator import evaluate_queue_scale

def parse_iso(ts: str) -> datetime:
    return datetime.fromisoformat(ts)

def dt_to_iso(dt: datetime) -> str:
    # isoformat mit space wie deine csv (optional, aber nice)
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
    ap.add_argument("--db", required=True, help="sqlite db, z.b. vessim.db")
    ap.add_argument("--table", default="vessim_results")
    ap.add_argument("--queue", default="test")
    ap.add_argument("--namespace", default=None, help="volcano queue ist oft cluster-scoped; wenn bei dir namespaced ist, setz das")
    ap.add_argument("--max-cpu", type=int, default=8, help="hard coded max queue cpu")
    ap.add_argument("--start", default="2025-12-01 16:20:10.945210")
    ap.add_argument("--end", default="2025-12-01 17:20:00.945210")
    ap.add_argument("--step-seconds", type=int, default=10)
    ap.add_argument("--no-sleep", action="store_true", help="replay so schnell wie möglich (kein echtes sleep)")
    args = ap.parse_args()

    start = parse_iso(args.start)
    end = parse_iso(args.end)
    step = timedelta(seconds=args.step_seconds)

    t = start
    last_cpu = None

    while t <= end:
        ts = dt_to_iso(t)
        scale, info = evaluate_queue_scale(args.db, args.table, ts)

        cpu = int(math.floor(args.max_cpu * scale))
        if cpu < 0:
            cpu = 0
        if cpu > args.max_cpu:
            cpu = args.max_cpu

        # optional: nur patchen wenn geändert
        if cpu != last_cpu:
            try:
                run_kubectl_patch(args.queue, cpu, args.namespace)
                print(f"[{ts}] patch queue={args.queue} cpu={cpu} (scale={scale}) nearest={info.get('nearest_time')} soc%={info.get('soc_percent')}")
                last_cpu = cpu
            except subprocess.CalledProcessError as e:
                print(f"[{ts}] kubectl patch failed: {e}\nstdout={e.stdout}\nstderr={e.stderr}")
        else:
            print(f"[{ts}] no change cpu={cpu} (scale={scale}) nearest={info.get('nearest_time')} soc%={info.get('soc_percent')}")

        if not args.no_sleep:
            time.sleep(args.step_seconds)

        t += step

if __name__ == "__main__":
    main()
