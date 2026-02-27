#!/usr/bin/env python3
from __future__ import annotations
import argparse
import csv
import os
import re
from datetime import datetime
from typing import Dict, List, Tuple, Any, Optional

import mysql.connector


def iso_to_epoch(ts: str) -> float:
    return datetime.fromisoformat(ts).timestamp()


def mysql_connect():
    return mysql.connector.connect(
        host=os.environ.get("MYSQL_HOST", "127.0.0.1"),
        port=int(os.environ.get("MYSQL_PORT", "3306")),
        user=os.environ.get("MYSQL_USER", "root"),
        password=os.environ.get("MYSQL_PASSWORD", ""),
        database=os.environ.get("MYSQL_DATABASE", "vessim"),
        autocommit=False,
    )


def sanitize_col(name: str) -> str:
    """
    mysql spaltenname:
    - '.' -> '_'
    - alles ausser [a-zA-Z0-9_] raus
    - wenn leer oder startet mit zahl -> prefix 'c_'
    """
    n = name.replace(".", "_")
    n = re.sub(r"[^a-zA-Z0-9_]", "_", n)
    if not n:
        n = "c_"
    if re.match(r"^[0-9]", n):
        n = "c_" + n
    return n


def infer_sql_type(colname: str) -> str:
    """
    sehr simpel für POC:
    - bekannte numeric cols -> DOUBLE
    - sonst TEXT
    """
    numeric = {
        "p_delta", "p_grid",
        "actor_states_k8s_cluster_p",
        "actor_states_solar_pv_p",
        "policy_state_charge_power",
        "storage_state_soc",
        "storage_state_charge_level",
        "storage_state_capacity",
        "storage_state_min_soc",
        "storage_state_c_rate",
        "time_epoch",
    }
    return "DOUBLE" if colname in numeric else "TEXT"


def create_table_if_needed(con, table: str, mapped_cols: List[str]):
    """
    erstellt table mit:
    - id BIGINT PK
    - simulation_name TEXT (index)
    - time TEXT
    - time_epoch DOUBLE (index)
    - alle gemappten csv cols (ausser time) als TEXT/DOUBLE
    """
    cur = con.cursor()

    columns_sql = [
        "`id` BIGINT AUTO_INCREMENT PRIMARY KEY",
        "`simulation_name` TEXT NOT NULL",
        "`time` TEXT NULL",
        "`time_epoch` DOUBLE NULL",
    ]

    # mapped_cols enthält auch 'time' -> überspringen, weil wir time schon haben
    for c in mapped_cols:
        if c in ("time", "time_epoch", "simulation_name"):
            continue
        col_type = infer_sql_type(c)
        columns_sql.append(f"`{c}` {col_type} NULL")

    cur.execute(f"CREATE TABLE IF NOT EXISTS `{table}` (\n  " + ",\n  ".join(columns_sql) + "\n)")

    # indexes (best effort)
    try:
        cur.execute(f"CREATE INDEX `idx_{table}_time_epoch` ON `{table}`(`time_epoch`)")
    except mysql.connector.Error:
        pass
    try:
        cur.execute(f"CREATE INDEX `idx_{table}_simulation_name` ON `{table}`(simulation_name(191))")
    except mysql.connector.Error:
        pass

    con.commit()


def to_float_or_none(v: str) -> Optional[float]:
    if v is None:
        return None
    s = v.strip()
    if s == "" or s.lower() == "none":
        return None
    try:
        return float(s)
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True, help="input csv, z.b. test-daten.csv")
    ap.add_argument("--table", default="vessim_results", help="mysql table name")
    ap.add_argument("--simulation-name", required=True, help="z.b. mg_k8s_solar_run1")
    ap.add_argument("--batch-size", type=int, default=500, help="insert batch size")
    args = ap.parse_args()

    with open(args.csv, "r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        if "time" not in fieldnames:
            raise SystemExit("csv braucht spalte 'time'")

        # map csv cols -> mysql cols
        mapping: Dict[str, str] = {c: sanitize_col(c) for c in fieldnames}
        mapped_cols = [mapping[c] for c in fieldnames]

        rows = list(reader)

    con = mysql_connect()
    try:
        create_table_if_needed(con, args.table, mapped_cols)

        # insert cols:
        # simulation_name, time, time_epoch, + alle anderen gemappten spalten (ohne time)
        insert_cols = ["simulation_name", "time", "time_epoch"]
        for c in fieldnames:
            mc = mapping[c]
            if mc == "time":
                continue
            if mc in ("simulation_name", "time_epoch"):
                continue
            insert_cols.append(mc)

        cols_sql = ",".join([f"`{c}`" for c in insert_cols])
        placeholders = ",".join(["%s"] * len(insert_cols))
        sql = f"INSERT INTO `{args.table}` ({cols_sql}) VALUES ({placeholders})"

        cur = con.cursor()

        batch: List[Tuple[Any, ...]] = []
        total = 0

        for r in rows:
            t = r.get("time", "")
            epoch = iso_to_epoch(t) if t else None

            values: List[Any] = [args.simulation_name, t, epoch]

            for c in fieldnames:
                mc = mapping[c]
                if mc == "time":
                    continue
                if mc in ("simulation_name", "time_epoch"):
                    continue

                v = r.get(c)

                # numeric cols als float
                if infer_sql_type(mc) == "DOUBLE":
                    values.append(to_float_or_none(v))
                else:
                    values.append(v)

            batch.append(tuple(values))
            if len(batch) >= args.batch_size:
                cur.executemany(sql, batch)
                con.commit()
                total += len(batch)
                batch = []

        if batch:
            cur.executemany(sql, batch)
            con.commit()
            total += len(batch)

        print(f"ok: {total} rows imported into mysql table {args.table} (simulation_name={args.simulation_name})")

    finally:
        try:
            con.close()
        except Exception:
            pass


if __name__ == "__main__":
    main()
