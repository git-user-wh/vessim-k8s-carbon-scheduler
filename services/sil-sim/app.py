import os
import re
import threading
import time
import vessim as vs
import requests
import pymysql
from datetime import datetime

MYSQL_HOST = os.getenv("MYSQL_HOST", "mysql")
MYSQL_DB   = os.getenv("MYSQL_DB",   "metrics")
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASS = os.getenv("MYSQL_PASS", "vessim")
POLL_INTERVAL = 10

MICROGRID = "datacenter"
STORAGE_MODE = os.getenv("STORAGE_MODE", "thread")

RUN_ID = os.getenv("VESSIM_RUN_ID") or os.getenv("HOSTNAME") or "run-unknown"


def sanitize_table(name: str) -> str:
    n = re.sub(r"[^a-zA-Z0-9_]", "_", name)
    if not n or re.match(r"^[0-9]", n):
        n = "t_" + n
    return n


TABLE = sanitize_table(RUN_ID)

def flatten(data):
    """Flatten microgrid JSON into a {col: value} dict."""
    row = {
        "time":                 data["time"],
        "p_delta":              data["p_delta"],
        "p_grid":               data["p_grid"],
        "storage_soc":          data["storage_state"]["soc"],
        "storage_charge_level": data["storage_state"]["charge_level"],
        "policy_charge_power":  data["policy_state"]["charge_power"],
    }
    for actor, info in data.get("actor_states", {}).items():
        row[f"actor_{actor}_power"] = info["power"]
    return row

def ensure_columns(conn, cols):
    with conn.cursor() as cur:
        cur.execute(f"SHOW COLUMNS FROM `{TABLE}`")
        existing = {row[0] for row in cur.fetchall()}
    new_cols = [c for c in cols if c not in existing and c != "time"]
    if new_cols:
        with conn.cursor() as cur:
            for col in new_cols:
                cur.execute(f"ALTER TABLE `{TABLE}` ADD COLUMN `{col}` DOUBLE")
        conn.commit()

def poll_and_store():
    time.sleep(15)
    conn = None
    while True:
        try:
            conn = pymysql.connect(host=MYSQL_HOST, user=MYSQL_USER,
                                   password=MYSQL_PASS, database=MYSQL_DB)
            with conn.cursor() as cur:
                cur.execute(
                    f"CREATE TABLE IF NOT EXISTS `{TABLE}` "
                    "(`time` DATETIME PRIMARY KEY)"
                )
            conn.commit()

            while True:
                resp = requests.get(f"http://localhost:8700/microgrids/{MICROGRID}", timeout=5)
                row = flatten(resp.json())

                ensure_columns(conn, row.keys())
                cols = ", ".join(f"`{c}`" for c in row)
                placeholders = ", ".join(["%s"] * len(row))
                with conn.cursor() as cur:
                    cur.execute(
                        f"REPLACE INTO `{TABLE}` ({cols}) VALUES ({placeholders})",
                        list(row.values())
                    )
                conn.commit()

                time.sleep(POLL_INTERVAL)

        except Exception as e:
            print(f"[poller] {e}")
            if conn:
                try: conn.close()
                except: pass
                conn = None
            time.sleep(10)

def insert_row(conn, row):
    ensure_columns(conn, row.keys())
    cols = ", ".join(f"`{c}`" for c in row)
    placeholders = ", ".join(["%s"] * len(row))
    with conn.cursor() as cur:
        cur.execute(
            f"REPLACE INTO `{TABLE}` ({cols}) VALUES ({placeholders})",
            list(row.values())
        )
    conn.commit()


class StoreController(vs.Controller):
    """Writes grid metrics to MySQL directly from each simulation step."""

    def __init__(self):
        self._conn = None

    def _ensure_conn(self):
        if self._conn is None:
            self._conn = pymysql.connect(host=MYSQL_HOST, user=MYSQL_USER,
                                         password=MYSQL_PASS, database=MYSQL_DB)
            with self._conn.cursor() as cur:
                cur.execute(
                    f"CREATE TABLE IF NOT EXISTS `{TABLE}` "
                    "(`time` DATETIME PRIMARY KEY)"
                )
            self._conn.commit()

    def step(self, now, microgrid_states):
        try:
            self._ensure_conn()
            for _name, state in microgrid_states.items():
                row = {
                    "time":                 now,
                    "p_delta":              state["p_delta"],
                    "p_grid":               state["p_grid"],
                    "storage_soc":          state["storage_state"]["soc"],
                    "storage_charge_level": state["storage_state"]["charge_level"],
                    "policy_charge_power":  state["policy_state"]["charge_power"],
                }
                for actor, info in state.get("actor_states", {}).items():
                    row[f"actor_{actor}_power"] = info["power"]
                insert_row(self._conn, row)
        except Exception as e:
            print(f"[StoreController] {e}")
            if self._conn:
                try: self._conn.close()
                except: pass
                self._conn = None


def main():
    environment = vs.Environment(sim_start=datetime(2022, 1, 1), step_size=10)

    server_load = vs.StaticSignal(-1000)
    server = vs.Actor(name="server", signal=server_load)

    KEPLER_POWER_QUERY = "sum(kepler_node_cpu_active_watts)"
    PROMETHEUS_URL = "http://kepler.kepler.svc.cluster.local:9102/metrics"
    KEPLER_FALLBACK_WATTS = float(os.getenv("KEPLER_FALLBACK_WATTS", "-500"))

    try:
        requests.get(PROMETHEUS_URL, timeout=3)
        k8s_power_signal = vs.PrometheusSignal(
            prometheus_url=PROMETHEUS_URL,
            query=KEPLER_POWER_QUERY,
            username=None,
            password=None,
        )
        print("Kepler reachable — using PrometheusSignal for k8s_cluster")
    except Exception:
        print(f"Kepler not reachable — falling back to StaticSignal({KEPLER_FALLBACK_WATTS} W)")
        k8s_power_signal = vs.StaticSignal(KEPLER_FALLBACK_WATTS)

    k8s_actor = vs.Actor(
        name="k8s_cluster",
        signal=k8s_power_signal,
    )

    battery = vs.SimpleBattery(capacity=5000, initial_soc=0.5)

    environment.add_microgrid(
        name="datacenter",
        actors=[server, k8s_actor],
        storage=battery
    )

    environment.add_controller(vs.Api(export_prometheus=True))

    if STORAGE_MODE == "step":
        environment.add_controller(StoreController())
    else:
        threading.Thread(target=poll_and_store, daemon=True).start()

    print("Starting simulation...")
    print("API available at http://localhost:8700")
    print("Metrics available at http://localhost:8700/metrics")

    environment.run(rt_factor=1.0)

if __name__ == "__main__":
    main()
