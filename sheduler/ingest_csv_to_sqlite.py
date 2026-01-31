#!/usr/bin/env python3
import csv
import sqlite3
import argparse
from datetime import datetime

TIME_COL = "time"

# du kannst hier felder erweitern, aber für POC reicht "alles als text" + time_epoch
KNOWN_FLOATS = {
    "p_delta", "p_grid",
    "actor_states.k8s_cluster.p",
    "actor_states.solar_pv.p",
    "policy_state.charge_power",
    "storage_state.soc",
    "storage_state.charge_level",
    "storage_state.capacity",
    "storage_state.min_soc",
    "storage_state.c_rate",
}

def parse_time_to_epoch(ts: str) -> float:
    # erwartet format wie: 2025-12-01 16:20:10.945210
    dt = datetime.fromisoformat(ts)
    return dt.timestamp()

def to_float_or_none(v: str):
    if v is None:
        return None
    v = v.strip()
    if v == "" or v.lower() == "none":
        return None
    try:
        return float(v)
    except Exception:
        return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True, help="pfad zur csv (z.b. test-daten.csv)")
    ap.add_argument("--db", required=True, help="sqlite db datei (z.b. vessim.db)")
    ap.add_argument("--table", default="vessim_results", help="tabellenname")
    args = ap.parse_args()

    with open(args.csv, "r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        if TIME_COL not in fieldnames:
            raise SystemExit(f"csv braucht spalte '{TIME_COL}'")

        # db init
        con = sqlite3.connect(args.db)
        cur = con.cursor()

        # tabelle: alle csv spalten als TEXT + time_epoch REAL
        cols_sql = []
        for col in fieldnames:
            if col == TIME_COL:
                cols_sql.append(f'"{col}" TEXT')
            elif col in KNOWN_FLOATS:
                cols_sql.append(f'"{col}" REAL')
            else:
                cols_sql.append(f'"{col}" TEXT')
        cols_sql.append('"time_epoch" REAL')

        cur.execute(f"""
            CREATE TABLE IF NOT EXISTS "{args.table}" (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                {", ".join(cols_sql)}
            )
        """)
        cur.execute(f'CREATE INDEX IF NOT EXISTS idx_{args.table}_time_epoch ON "{args.table}"(time_epoch)')
        con.commit()

        # insert
        insert_cols = fieldnames + ["time_epoch"]
        placeholders = ",".join(["?"] * len(insert_cols))
        
        col_list = ",".join([f'"{c}"' for c in insert_cols])
        sql = f'INSERT INTO "{args.table}" ({col_list}) VALUES ({placeholders})'

        n = 0
        for row in reader:
            t = row.get(TIME_COL, "")
            epoch = parse_time_to_epoch(t) if t else None

            values = []
            for c in fieldnames:
                v = row.get(c)
                if c in KNOWN_FLOATS:
                    values.append(to_float_or_none(v))
                else:
                    values.append(v)
            values.append(epoch)

            cur.execute(sql, values)
            n += 1

        con.commit()
        con.close()

    print(f"ok: {n} rows in {args.db} table {args.table}")

if __name__ == "__main__":
    main()
