#!/usr/bin/env python3
import argparse
import json
import math
import subprocess
import time
import csv
import sys
from datetime import datetime, timedelta

from db_mysql import get_mysql_config_from_env, get_nearest_soc_row, get_nearest_metrics_row
from evaluator import evaluate_queue_scale_from_soc, evaluate_queue_scale_from_metrics, evaluate_queue_scale_from_carbon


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
    
    # NEU: Argument für die Log-Datei
    ap.add_argument("--logfile", default="scheduler_log.csv", help="Pfad zur Log-Datei")

    # wenn deine spalten anders heißen, kannst du die hier setzen
    ap.add_argument("--time-col", default="time_epoch")
    ap.add_argument("--soc-col", default="storage_state.soc")
    ap.add_argument("--carbon-col", default="actor_states.grid_carbon.p") # Hinzugefügt, da es unten genutzt wird

    args = ap.parse_args()

    cfg = get_mysql_config_from_env()

    start = parse_iso(args.start)
    end = parse_iso(args.end)
    step = timedelta(seconds=args.step_seconds)

    t = start
    last_cpu = None
    
    # NEU: CSV Log-Datei initialisieren
    print(f"Schreibe Logs nach: {args.logfile}")
    try:
        with open(args.logfile, mode='w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["real_time", "sim_time", "queue", "cpu_limit", "scale_factor", "carbon_intensity", "action"])
    except IOError as e:
        print(f"Konnte Logdatei nicht öffnen: {e}")
        sys.exit(1)

    while t <= end:
        ts = dt_to_iso(t)
        real_now = datetime.now().strftime("%Y-%m-%d %H:%M:%S") # Reale Zeit für Abgleich

        # db lookup (nearest timestamp)
        row = None
        try:
            # Aufruf der neuen Funktion
            row = get_nearest_metrics_row(
                cfg=cfg,
                table=args.table,
                timestamp_iso=ts,
                time_col=args.time_col,
                soc_col=args.soc_col,
                carbon_col=args.carbon_col,
            )
        except Exception as e:
            scale, info = 1.0, {"reason": "db_error", "error": str(e)}
        else:
            if not row:
                scale, info = 1.0, {"reason": "no_data"}
            else:
                # Wir entpacken die 3 Werte, ignorieren den SOC (_) und nutzen carbon
                nearest_time, _, carbon = row
                scale, info = evaluate_queue_scale_from_carbon(ts, nearest_time, carbon)

        cpu = int(math.floor(args.max_cpu * scale))
        if cpu < 0: cpu = 0
        if cpu > args.max_cpu: cpu = args.max_cpu

        carbon_val = info.get('carbon_intensity', 'N/A')
        action_taken = "NO_CHANGE"

        # Print-Statements anpassen, um den CO2-Wert zu sehen
        if cpu != last_cpu:
            try:
                run_kubectl_patch(args.queue, cpu, args.namespace)
                action_taken = "PATCHED"
                msg = (f"[{real_now} | SIM: {ts}] PATCH queue={args.queue} cpu={cpu} "
                       f"(scale={scale:.2f}) CO2={carbon_val} lbs/MWh")
                print(msg)
                last_cpu = cpu
            except subprocess.CalledProcessError as e:
                action_taken = "ERROR"
                print(f"[{real_now} | SIM: {ts}] kubectl patch failed: {e}")
        else:
            msg = (f"[{real_now} | SIM: {ts}] no change cpu={cpu} "
                   f"(scale={scale:.2f}) CO2={carbon_val} lbs/MWh")
            print(msg)
            
        # NEU: Daten an die CSV anhängen
        try:
            with open(args.logfile, mode='a', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([real_now, ts, args.queue, cpu, f"{scale:.2f}", carbon_val, action_taken])
        except IOError as e:
            print(f"Fehler beim Schreiben in Logdatei: {e}")

        if not args.no_sleep:
            time.sleep(args.step_seconds)

        t += step


if __name__ == "__main__":
    main()