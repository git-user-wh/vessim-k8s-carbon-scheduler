#!/usr/bin/env python3
from __future__ import annotations
import os
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Tuple

import mysql.connector


@dataclass
class MySQLConfig:
    host: str
    port: int
    user: str
    password: str
    database: str


def iso_to_epoch(ts: str) -> float:
    return datetime.fromisoformat(ts).timestamp()


def get_mysql_config_from_env() -> MySQLConfig:
    # du kannst die env vars so setzen:
    # MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE
    return MySQLConfig(
        host=os.environ.get("MYSQL_HOST", "127.0.0.1"),
        port=int(os.environ.get("MYSQL_PORT", "3306")),
        user=os.environ.get("MYSQL_USER", "root"),
        password=os.environ.get("MYSQL_PASSWORD", ""),
        database=os.environ.get("MYSQL_DATABASE", "vessim"),
    )


def connect(cfg: MySQLConfig):
    return mysql.connector.connect(
        host=cfg.host,
        port=cfg.port,
        user=cfg.user,
        password=cfg.password,
        database=cfg.database,
    )


def get_nearest_soc_row(
    cfg: MySQLConfig,
    table: str,
    timestamp_iso: str,
    time_col: str = "time_epoch",
    soc_col: str = "storage_state_soc",
) -> Optional[Tuple[str, float, Optional[float]]]:
    """
    erwartetes schema (empfohlen):
    - time (DATETIME oder TEXT) optional
    - time_epoch (DOUBLE) für nearest lookup
    - storage_state_soc (DOUBLE) (soc 0..1 oder 0..100)

    return: (time_str, time_epoch, soc) oder None
    """
    target = iso_to_epoch(timestamp_iso)

    con = connect(cfg)
    try:
        cur = con.cursor()

        # ORDER BY ABS(...) ist ok für POC. später kann man das effizienter machen.
        q = f"""
            SELECT `time`, `{time_col}`, `{soc_col}`
            FROM `{table}`
            WHERE `{time_col}` IS NOT NULL
            ORDER BY ABS(`{time_col}` - %s)
            LIMIT 1
        """
        cur.execute(q, (target,))
        row = cur.fetchone()
        if not row:
            return None

        time_val, epoch_val, soc_val = row

        # normalize time to string
        if isinstance(time_val, datetime):
            time_str = time_val.isoformat(sep=" ")
        else:
            time_str = str(time_val)

        # epoch_val kann Decimal sein
        epoch_f = float(epoch_val) if epoch_val is not None else None
        soc_f = float(soc_val) if soc_val is not None else None

        return (time_str, epoch_f, soc_f)
    finally:
        try:
            con.close()
        except Exception:
            pass
