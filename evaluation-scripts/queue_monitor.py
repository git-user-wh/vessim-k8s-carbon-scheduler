#!/usr/bin/env python3
import argparse
import json
import subprocess
import time
import csv
from datetime import datetime

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--namespace", default="dev")
    ap.add_argument("--interval", type=int, default=60)
    ap.add_argument("--outfile", default="job_monitor_log.csv")
    args = ap.parse_args()

    print(f"Starte Monitor. Schreibe Daten nach: {args.outfile}")

    # CSV Datei initialisieren und Header schreiben
    with open(args.outfile, mode='w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["time", "total_jobs", "running_jobs", "pending_jobs", "completed_jobs"])

    while True:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            cmd = ["kubectl", "get", "vcjob", "-n", args.namespace, "-o", "json"]
            res = subprocess.run(cmd, check=True, capture_output=True, text=True)
            data = json.loads(res.stdout)

            jobs = data.get("items", [])
            running = pending = completed = 0

            for j in jobs:
                status = j.get("status", {}).get("state", {}).get("phase", "Unknown")
                if status == "Running": running += 1
                elif status == "Pending": pending += 1
                elif status in ["Completed", "Terminated", "Failed"]: completed += 1

            # Daten an die CSV anhängen
            with open(args.outfile, mode='a', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([now, len(jobs), running, pending, completed])

            print(f"[{now}] Logged: {running} Running | {pending} Pending")
                
        except Exception as e:
            print(f"[{now}] Fehler: {e}")

        time.sleep(args.interval)

if __name__ == "__main__":
    main()