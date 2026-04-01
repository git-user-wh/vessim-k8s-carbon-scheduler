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


def get_mysql_config_from_env() -> MySQLConfig:
    return MySQLConfig(
        host=os.environ.get("MYSQL_HOST", "127.0.0.1"),
        port=int(os.environ.get("MYSQL_PORT", "3306")),
        user=os.environ.get("MYSQL_USER", "root"),
        password=os.environ.get("MYSQL_PASSWORD", ""),
        database=os.environ.get("MYSQL_DATABASE", "metrics"),
    )


def connect(cfg: MySQLConfig):
    return mysql.connector.connect(
        host=cfg.host,
        port=cfg.port,
        user=cfg.user,
        password=cfg.password,
        database=cfg.database,
    )

def get_nearest_metrics_row(
    cfg: MySQLConfig,
    table: str,
    timestamp_iso: str,
    time_col: str = "time",
    soc_col: str = "storage_state.soc",
    carbon_col: str = "actor_states.grid_carbon.p", # NEUE SPALTE
) -> Optional[Tuple[str, float, float]]:
    target = datetime.fromisoformat(timestamp_iso)
    con = connect(cfg)

    try:
        cur = con.cursor()
        # Query um die Carbon-Spalte erweitert
        q = f"""
            SELECT `{time_col}`, `{soc_col}`, `{carbon_col}`
            FROM `{table}`
            ORDER BY ABS(TIMESTAMPDIFF(SECOND, `{time_col}`, %s))
            LIMIT 1
        """

        cur.execute(q, (target,))
        row = cur.fetchone()

        if not row:
            return None

        time_val, soc_val, carbon_val = row

        if isinstance(time_val, datetime):
            time_str = time_val.isoformat(sep=" ")
        else:
            time_str = str(time_val)

        soc = float(soc_val) if soc_val is not None else None
        carbon = float(carbon_val) if carbon_val is not None else None

        # Wir geben jetzt 3 Werte zurück!
        return (time_str, soc, carbon)

    finally:
        try:
            con.close()
        except Exception:
            pass

def get_nearest_soc_row(
    cfg: MySQLConfig,
    table: str,
    timestamp_iso: str,
    time_col: str = "time",
    soc_col: str = "storage_state.soc",
) -> Optional[Tuple[str, float]]:
    """
    erwartetes schema:

    time DATETIME
    storage_state.soc DOUBLE

    return:
    (time_str, soc)
    """

    target = datetime.fromisoformat(timestamp_iso)

    con = connect(cfg)

    try:
        cur = con.cursor()

        q = f"""
            SELECT `{time_col}`, `{soc_col}`
            FROM `{table}`
            ORDER BY ABS(TIMESTAMPDIFF(SECOND, `{time_col}`, %s))
            LIMIT 1
        """

        cur.execute(q, (target,))
        row = cur.fetchone()

        if not row:
            return None

        time_val, soc_val = row

        if isinstance(time_val, datetime):
            time_str = time_val.isoformat(sep=" ")
        else:
            time_str = str(time_val)

        soc = float(soc_val) if soc_val is not None else None

        return (time_str, soc)

    finally:
        try:
            con.close()
        except Exception:
            pass