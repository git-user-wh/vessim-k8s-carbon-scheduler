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


def get_nearest_soc_row(
    cfg: MySQLConfig,
    table: str,
    timestamp_iso: str,
    time_col: str = "time",
    soc_col: str = "storage_soc",
) -> Optional[Tuple[str, float]]:
    """
    schema laut deinem writer:

    time DATETIME PRIMARY KEY
    storage_soc DOUBLE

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

        soc_f = float(soc_val) if soc_val is not None else None

        return (time_str, soc_f)

    finally:
        try:
            con.close()
        except Exception:
            pass