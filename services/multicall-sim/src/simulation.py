import os
import re
import time
from pathlib import Path

import hydra
import pymysql
import vessim as vs
from hydra.utils import get_original_cwd
from omegaconf import DictConfig, OmegaConf


def mysql_connect():
    return pymysql.connect(
        host=os.environ.get("MYSQL_HOST", "mysql.default.svc.cluster.local"),
        port=int(os.environ.get("MYSQL_PORT", "3306")),
        user=os.environ.get("MYSQL_USER", "root"),
        password=os.environ.get("MYSQL_PASSWORD", "vessim"),
        database=os.environ.get("MYSQL_DATABASE", "metrics"),
        autocommit=False,
    )


def sanitize_table(name: str) -> str:
    n = re.sub(r"[^a-zA-Z0-9_]", "_", name)
    if not n or re.match(r"^[0-9]", n):
        n = "t_" + n
    return n


def _sql_type(dtype) -> str:
    if hasattr(dtype, "kind"):
        if dtype.kind in ("i", "u"):
            return "BIGINT NULL"
        if dtype.kind == "f":
            return "DOUBLE NULL"
    return "TEXT NULL"


def create_table(conn, table: str, df):
    col_defs = ", ".join(f"`{col}` {_sql_type(df[col].dtype)}" for col in df.columns)
    with conn.cursor() as cur:
        cur.execute(
            f"CREATE TABLE IF NOT EXISTS `{table}` ("
            "`time` DATETIME PRIMARY KEY,"
            f"{col_defs}"
            ")"
        )
    conn.commit()


@hydra.main(config_path="conf", config_name="default_config", version_base=None)
def main(cfg: DictConfig) -> None:
    print(OmegaConf.to_yaml(cfg))
    sim(cfg.sim_start, cfg.step_size, cfg.duration_seconds, cfg.load_w, cfg.solar_w,
        cfg.battery.capacity_wh, cfg.battery.initial_soc, cfg.battery.min_soc)


def sim(cstart, cstep, cdur, cload, csolar, cbat_cap, cbat_init, cbat_soc):
    run_id = os.environ.get("VESSIM_RUN_ID") or os.environ.get("HOSTNAME") or "run-unknown"
    out_dir = Path(get_original_cwd()) / "outputs" / "vessim" / run_id
    out_dir.mkdir(parents=True, exist_ok=True)

    env = vs.Environment(
        sim_start=cstart,
        step_size=cstep,  # seconds
    )

    load = vs.Actor(
        name="load",
        signal=vs.StaticSignal(cload),  # W
    )

    solar = vs.Actor(
        name="solar",
        signal=vs.StaticSignal(csolar),  # W
    )

    battery = vs.SimpleBattery(
        capacity=cbat_cap,      # Wh
        initial_soc=cbat_init,
        min_soc=cbat_soc,
    )
    logger = vs.MemoryLogger()
    env.add_controller(logger)

    microgrid = env.add_microgrid(
        name="microgrid-1",
        actors=[load, solar],
        storage=battery,
        grid_signals={},
    )
    time.sleep(30)

    env.run(until=cdur)

    print("Simulation ist fertig:", microgrid.name)
    df = logger.to_df()
    print(df)

    columns = list(df.columns)
    col_names = ", ".join(f"`{c}`" for c in columns)
    placeholders = ", ".join(["%s"] * len(columns))

    table = sanitize_table(run_id)
    conn = mysql_connect()
    create_table(conn, table, df)
    with conn:
        with conn.cursor() as cur:
            for ts, row in df.iterrows():
                ts_val = ts[0] if isinstance(ts, tuple) else ts
                cur.execute(
                    f"INSERT INTO `{table}` (time, {col_names}) VALUES (%s, {placeholders})",
                    [ts_val] + [row.get(c) for c in columns],
                )
        conn.commit()


if __name__ == "__main__":
    main()
