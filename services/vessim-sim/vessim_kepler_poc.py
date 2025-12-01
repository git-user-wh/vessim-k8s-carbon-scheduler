from datetime import datetime
import vessim as vs

# --- 1) Simulationseinstellungen ---
sim_start = datetime.now()
step_size = 10      # 10s pro Schritt
sim_duration = 3600 # 1h in Sekunden

# --- 2) Actor: K8s-Cluster aus Prometheus/Kepler ---

# Passe diese Werte an deine Umgebung an:
PROMETHEUS_URL = "http://localhost:9090"  # oder deine NodePort/Ingress-URL

# Beispielquery für Kepler (Leistung in Watt):
KEPLER_POWER_QUERY = """
sum(kepler_node_cpu_active_watts)
"""

k8s_power_signal = vs.PrometheusSignal(
    prometheus_url=PROMETHEUS_URL,
    query=KEPLER_POWER_QUERY,
    # wenn du kein Basic Auth benutzt, kannst du username/password ggf. weglassen
    username=None,
    password=None,
)

k8s_actor = vs.Actor(
    name="k8s_cluster",
    # Verbraucher → negative Leistung
    signal=k8s_power_signal,
)

# --- 3) Actor: Solarzelle mit konstanter Produktion ---

# z.B. 800 W konstante Produktion
solar_power_watt = 0.0

solar_signal = vs.StaticSignal(value=solar_power_watt)

solar_actor = vs.Actor(
    name="solar_pv",
    # Erzeuger → positive Leistung
    signal=solar_signal,
)

# --- 4) Batterie definieren ---

# Batteriekapazität (z.B. 10 kWh = 10000 Wh)
battery_capacity_wh = 10_000

battery = vs.SimpleBattery(
    capacity=battery_capacity_wh,
    initial_soc=0.5,  # 50% Ladezustand zum Start
)

# --- 5) Environment + Microgrid aufbauen ---

env = vs.Environment(
    sim_start=sim_start,
    step_size=step_size,
)

microgrid = env.add_microgrid(
    name="mg_k8s_solar",
    actors=[k8s_actor, solar_actor],
    storage=battery,
    # optional: wenn du zusätzlich noch eine Grid-/Carbon-Signalquelle willst
    # grid_signals={
    #     "mci_index": vs.WatttimeSignal(
    #         username="username",
    #         password="xxxxxxxx",
    #         location=(52.5200, 13.4050),  # Berlin
    #     )
    # },
)

# --- 6) Controller: z.B. Monitor + API/Prometheus-Export ---

# CSV-Monitor für eine erste Auswertung
monitor = vs.Monitor(microgrids=[microgrid],outfile="vessim_poc_results.csv")
env.add_controller(monitor)

# API-Controller mit Prometheus-Export (damit dein Prometheus auch die Simulation sieht)
api_controller = vs.Api(
    [microgrid],
    export_prometheus=True,      # öffnet einen HTTP-Endpoint
    # ggf. weitere Parameter wie host/port je nach Implementierung
)
env.add_controller(api_controller)

# --- 7) Simulation starten (Echtzeit) ---

if __name__ == "__main__":
    # until = Simulationsdauer in Sekunden ab sim_start
    env.run(
        until=sim_duration,
        rt_factor=1.0,  # Echtzeit
    )
