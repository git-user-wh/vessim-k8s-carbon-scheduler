import json
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import argparse

def main():
    # ==========================================
    # 0. COMMANDLINE PARAMETER SETUP
    # ==========================================
    parser = argparse.ArgumentParser(description="Verrechnung und Plot von CPU, Watt und Carbon Emissions.")
    parser.add_argument("--sync", action="store_true", help="Synchronisiert den Start-Zeitstempel des Scheduler-Logs mit der CPU-Log")
    args = parser.parse_args()

    # ==========================================
    # 1. PROMETHEUS DATEN LADEN (CPU)
    # ==========================================
    with open("real_cpu_usage.json", "r") as f:
        prom_data = json.load(f)

    values = prom_data["data"]["result"][0]["values"]
    df_cpu = pd.DataFrame(values, columns=["timestamp", "cpu_usage"])

    df_cpu["timestamp"] = pd.to_datetime(df_cpu["timestamp"], unit="s")
    df_cpu["cpu_usage"] = df_cpu["cpu_usage"].astype(float)
    df_cpu = df_cpu.sort_values("timestamp")

    # ==========================================
    # 2. VESSIM/SCHEDULER DATEN LADEN (CARBON)
    # ==========================================
    df_carbon = pd.read_csv("scheduler_log.csv")
    df_carbon["real_time"] = pd.to_datetime(df_carbon["real_time"])

    # Logik für die Zeitstempel-Synchronisierung
    if args.sync:
        cpu_start_time = df_cpu["timestamp"].min()
        log_start_time = df_carbon["real_time"].min()
        time_offset = cpu_start_time - log_start_time
        df_carbon["timestamp"] = df_carbon["real_time"] + time_offset
        print(f"[Info] Zeitstempel synchronisiert. Offset: {time_offset}")
    else:
        df_carbon["timestamp"] = df_carbon["real_time"]

    df_carbon["carbon_intensity"] = df_carbon["carbon_intensity"].astype(float)
    df_carbon = df_carbon.sort_values("timestamp")
    df_carbon = df_carbon[["timestamp", "carbon_intensity"]].dropna()

# ==========================================
    # 3. DATEN SYNCHRONISIEREN (MERGE)
    # ==========================================
    # FIX: Beide Zeitstempel auf exakt die gleiche Auflösung (Nanosekunden) zwingen
    df_cpu["timestamp"] = df_cpu["timestamp"].astype("datetime64[ns]")
    df_carbon["timestamp"] = df_carbon["timestamp"].astype("datetime64[ns]")

    # Jetzt klappt der Merge problemlos
    df_merged = pd.merge_asof(
        df_cpu, 
        df_carbon, 
        on="timestamp", 
        direction="backward"
    )
    
    df_merged = pd.merge_asof(
        df_cpu, 
        df_carbon, 
        on="timestamp", 
        direction="backward"
    )

    # ==========================================
    # 4. MATHEMATIK: CPU ZU WATT & CARBON BERECHNEN
    # ==========================================
    MIN_WATTS_PER_CORE = 0.4742621527777778
    MAX_WATTS_PER_CORE = 1.6929615162037037
    CPU_LIMIT = 4.0 

    # Leistung (Watt)
    idle_power = CPU_LIMIT * MIN_WATTS_PER_CORE
    dynamic_power = df_merged["cpu_usage"] * (MAX_WATTS_PER_CORE - MIN_WATTS_PER_CORE)
    df_merged["power_watts"] = idle_power + dynamic_power

    # Zeitdifferenz in Stunden
    df_merged["time_delta_hours"] = df_merged["timestamp"].diff().dt.total_seconds() / 3600.0
    df_merged["time_delta_hours"] = df_merged["time_delta_hours"].fillna(0)

    # Energie in kWh
    df_merged["energy_kwh"] = (df_merged["power_watts"] / 1000.0) * df_merged["time_delta_hours"]

    # Absoluter Carbon Ausstoß für das Zeitfenster (für die Summe)
    df_merged["carbon_emissions"] = df_merged["energy_kwh"] * df_merged["carbon_intensity"]
    
    # Emissionsrate (z.B. lbs CO2 / Stunde) für den Graphen
    # Rate * Zeit = Emissionen (deshalb entspricht die Fläche unter dieser Kurve dem Total Carbon)
    df_merged["emission_rate"] = (df_merged["power_watts"] / 1000.0) * df_merged["carbon_intensity"]

    # Summen berechnen
    total_carbon = df_merged["carbon_emissions"].sum()
    total_energy = df_merged["energy_kwh"].sum()

    print(f"Gesamtenergieverbrauch: {total_energy:.6f} kWh")
    print(f"Gesamte CO2-Emissionen: {total_carbon:.6f}")

    # ==========================================
    # 5. PLOTTEN & SPEICHERN
    # ==========================================
    fig, ax1 = plt.subplots(figsize=(12, 6))

    # Kurve 1: Leistung in Watt auf der linken Y-Achse
    color_power = 'tab:blue'
    ax1.set_xlabel('Zeit')
    ax1.set_ylabel('Leistung (Watt)', color=color_power)
    line1, = ax1.plot(df_merged['timestamp'], df_merged['power_watts'], color=color_power, linewidth=2, label='Pod Stromverbrauch (Watt)')
    ax1.tick_params(axis='y', labelcolor=color_power)

    # Kurve 2: Tatsächliche CO2-Emissionsrate auf der rechten Y-Achse
    ax2 = ax1.twinx()  
    color_carbon = 'tab:red'
    ax2.set_ylabel('CO2 Emissionsrate', color=color_carbon)  
    line2, = ax2.plot(df_merged['timestamp'], df_merged['emission_rate'], color=color_carbon, linewidth=2, label='CO2 Emissionsrate')
    ax2.tick_params(axis='y', labelcolor=color_carbon)

    # FLÄCHE UNTER DER KURVE FÜLLEN
    fill = ax2.fill_between(df_merged['timestamp'], 0, df_merged['emission_rate'], color=color_carbon, alpha=0.2, label='Total Carbon (Fläche)')

    # Textbox für die absoluten Werte im Graphen (oben links)
    textstr = f'Metriken:\nTotal Carbon: {total_carbon:.4f}\nTotal Energy: {total_energy:.4f} kWh'
    props = dict(boxstyle='round', facecolor='white', alpha=0.9, edgecolor='gray')
    ax1.text(0.02, 0.95, textstr, transform=ax1.transAxes, fontsize=11,
             verticalalignment='top', bbox=props)

    # Legenden zusammenführen
    lines = [line1, line2, fill]
    labels = [l.get_label() for l in lines]
    # Legende etwas weiter unten platzieren, damit sie nicht mit der Textbox überlappt
    ax1.legend(lines, labels, loc='upper left', bbox_to_anchor=(0.02, 0.75))

    # Titel und Layout
    title_sync_status = "Synchronisiert" if args.sync else "Nicht Synchronisiert"
    plt.title(f"Stromverbrauch und resultierende CO2-Emissionen ({title_sync_status})")
    fig.tight_layout()
    ax1.grid(True, alpha=0.3)

    # Bild speichern
    filename = 'evaluation_plot_synced.png' if args.sync else 'evaluation_plot.png'
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    print(f"[Erfolg] Graph als '{filename}' gespeichert.")

if __name__ == "__main__":
    main()