import json
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

# ==========================================
# 1. PROMETHEUS DATEN LADEN (CPU)
# ==========================================
# JSON-Datei laden
with open("real_cpu_usage.json", "r") as f:
    prom_data = json.load(f)

# Extrahieren der Zeitstempel und Werte aus dem verschachtelten JSON
values = prom_data["data"]["result"][0]["values"]

# In ein Pandas DataFrame umwandeln
df_cpu = pd.DataFrame(values, columns=["timestamp", "cpu_usage"])

# Typen korrigieren: Timestamp (Unix-Sekunden) zu echtem Datum, CPU zu Float
df_cpu["timestamp"] = pd.to_datetime(df_cpu["timestamp"], unit="s")
df_cpu["cpu_usage"] = df_cpu["cpu_usage"].astype(float)
df_cpu = df_cpu.sort_values("timestamp")

# ==========================================
# 2. VESSIM/SCHEDULER DATEN LADEN (CARBON)
# ==========================================
# Wir nehmen an, deine Log-Datei heißt 'scheduler_log.csv'
df_carbon = pd.read_csv("scheduler_log.csv")

# Den realen Zeitstempel nutzen (den wir vorher extra ins Skript eingebaut haben)
df_carbon["timestamp"] = pd.to_datetime(df_carbon["real_time"])
df_carbon["carbon_intensity"] = df_carbon["carbon_intensity"].astype(float)
df_carbon = df_carbon.sort_values("timestamp")

# Nur die relevanten Spalten behalten
df_carbon = df_carbon[["timestamp", "carbon_intensity"]].dropna()

# ==========================================
# 3. DATEN SYNCHRONISIEREN (MERGE)
# ==========================================
# pd.merge_asof sucht für jeden CPU-Zeitstempel den passendsten Carbon-Wert
df_merged = pd.merge_asof(
    df_cpu, 
    df_carbon, 
    on="timestamp", 
    direction="backward" # Nimmt den Carbon-Wert, der als letztes gültig war
)

# ==========================================
# 4. MATHEMATIK: CARBON-FOOTPRINT BERECHNEN
# ==========================================
# Um die "Fläche unter der Kurve" (Integral) zu berechnen, brauchen wir die Zeitdifferenz
# zwischen den Messpunkten in Stunden (da die Carbon-Intensität oft pro MWh oder kWh angegeben wird).
df_merged["time_delta_hours"] = df_merged["timestamp"].diff().dt.total_seconds() / 3600.0

# Fehlenden ersten Wert mit 0 füllen
df_merged["time_delta_hours"] = df_merged["time_delta_hours"].fillna(0)

# Physik-Faktor: Wie viel Watt verbraucht eine voll ausgelastete CPU auf deinem Cluster?
# Beispiel: 50 Watt pro CPU (0.05 kW). Das musst du für dein Paper grob abschätzen.
KILOWATT_PER_CPU = 0.050 

# Berechnung der Energie (kWh) für diesen kleinen Zeitabschnitt
df_merged["energy_kwh"] = df_merged["cpu_usage"] * KILOWATT_PER_CPU * df_merged["time_delta_hours"]

# Berechnung der Emissionen (z.B. Gramm CO2 oder lbs CO2)
df_merged["carbon_emissions"] = df_merged["energy_kwh"] * df_merged["carbon_intensity"]

# Gesamtsumme berechnen (Das Volumen unter der Kurve!)
total_carbon = df_merged["carbon_emissions"].sum()
total_energy = df_merged["energy_kwh"].sum()

print(f"Gesamtenergieverbrauch: {total_energy:.4f} kWh")
print(f"Gesamte CO2-Emissionen: {total_carbon:.4f}")

# ==========================================
# 5. PLOTTEN (Visualisierung für das Paper)
# ==========================================
fig, ax1 = plt.subplots(figsize=(12, 6))

# Kurve 1: CPU Nutzung (Linke Y-Achse)
color = 'tab:blue'
ax1.set_xlabel('Zeit')
ax1.set_ylabel('CPU Auslastung (Cores)', color=color)
ax1.plot(df_merged['timestamp'], df_merged['cpu_usage'], color=color, linewidth=2, label='CPU Usage')
ax1.tick_params(axis='y', labelcolor=color)

# Kurve 2: Carbon Intensität (Rechte Y-Achse)
ax2 = ax1.twinx()  
color = 'tab:green'
ax2.set_ylabel('Carbon Intensität (lbs/MWh)', color=color)  
ax2.plot(df_merged['timestamp'], df_merged['carbon_intensity'], color=color, linestyle='--', linewidth=2, label='Grid Carbon')
ax2.tick_params(axis='y', labelcolor=color)

# Titel und Raster
plt.title(f"CPU Last vs. Grid Carbon (Total CO2: {total_carbon:.2f})")
fig.tight_layout()
plt.grid(True, alpha=0.3)
plt.show()