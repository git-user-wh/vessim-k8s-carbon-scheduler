#!/usr/bin/env python3
import sqlite3
from datetime import datetime

def iso_to_epoch(ts: str) -> float:
    return datetime.fromisoformat(ts).timestamp()

def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))

def soc_to_percent(soc_value):
    """
    - wenn soc in [0..1] -> *100
    - wenn soc in [0..100] -> so lassen
    """
    if soc_value is None:
        return None
    try:
        x = float(soc_value)
    except Exception:
        return None
    if 0.0 <= x <= 1.0:
        return x * 100.0
    return x

def get_nearest_row(con: sqlite3.Connection, table: str, timestamp_iso: str):
    target = iso_to_epoch(timestamp_iso)
    cur = con.cursor()
    cur.execute(
        f"""
        SELECT "time", "time_epoch", "storage_state.soc"
        FROM "{table}"
        WHERE time_epoch IS NOT NULL
        ORDER BY ABS(time_epoch - ?)
        LIMIT 1
        """,
        (target,),
    )
    row = cur.fetchone()
    return row  # (time, time_epoch, soc)

def capacity_scale_from_soc_percent(soc_percent: float) -> float:
    """
    1 regel, stufen:
    - <60%  -> 0.90
    - <80%  -> 0.95
    - sonst -> 1.00
    """
    if soc_percent is None:
        return 1.0
    if soc_percent <= 10.0:
        return 0.55
    if soc_percent <= 20.0:
        return 0.75
    if soc_percent <= 40.0:
        return 0.80
    if soc_percent <= 60.0:
        return 0.90
    if soc_percent <= 80.0:
        return 0.95
    return 1.00

def evaluate_queue_scale(db_path: str, table: str, timestamp_iso: str):
    """
    gibt zurück:
    - scale (0..1)
    - details dict (für logs)
    """
    con = sqlite3.connect(db_path)
    try:
        row = get_nearest_row(con, table, timestamp_iso)
        if not row:
            return 1.0, {"reason": "no_data"}
        nearest_time, nearest_epoch, soc = row
        soc_percent = soc_to_percent(soc)
        scale = capacity_scale_from_soc_percent(soc_percent)
        scale = clamp(scale, 0.0, 1.0)
        return scale, {
            "request_time": timestamp_iso,
            "nearest_time": nearest_time,
            "soc_raw": soc,
            "soc_percent": soc_percent,
            "scale": scale,
        }
    finally:
        con.close()
