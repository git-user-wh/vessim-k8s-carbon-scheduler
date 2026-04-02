import json
import pandas as pd
import matplotlib.pyplot as plt

def main():
    # 1. CPU-Daten aus der JSON-Datei laden
    with open('real_cpu_usage.json', 'r') as f:
        cpu_json = json.load(f)
    
    cpu_values = cpu_json['data']['result'][0]['values']
    df_cpu = pd.DataFrame(cpu_values, columns=['timestamp', 'cpu_usage'])
    df_cpu['timestamp'] = pd.to_datetime(df_cpu['timestamp'], unit='s')
    df_cpu['cpu_usage'] = df_cpu['cpu_usage'].astype(float)

    # 2. Scheduler Log aus der CSV-Datei laden
    df_log = pd.read_csv('scheduler_log.csv')
    df_log['real_time'] = pd.to_datetime(df_log['real_time'])

    # --- NEU: Zeitstempel synchronisieren ---
    # Finde den jeweils allerersten Zeitpunkt beider Datensätze
    cpu_start_time = df_cpu['timestamp'].min()
    log_start_time = df_log['real_time'].min()

    # Berechne die Differenz (Offset) zwischen dem CPU-Start und dem Log-Start
    time_offset = cpu_start_time - log_start_time

    # Verschiebe alle CSV-Zeiten um diesen Offset
    df_log['adjusted_time'] = df_log['real_time'] + time_offset
    
    print(f"Zeit-Offset berechnet: {time_offset}")
    print(f"Neuer Startzeitpunkt für Logs: {df_log['adjusted_time'].min()}")
    # ----------------------------------------

    # 3. Plotten der Daten
    fig, ax1 = plt.subplots(figsize=(12, 6))

    # X-Achse
    ax1.set_xlabel('Synchronisierte Zeit')

    # Y-Achse 1: CPU Auslastung (Blau)
    color_cpu = 'tab:blue'
    ax1.set_ylabel('CPU Auslastung', color=color_cpu)
    line1, = ax1.plot(df_cpu['timestamp'], df_cpu['cpu_usage'], color=color_cpu, label='CPU Auslastung', linewidth=2)
    ax1.tick_params(axis='y', labelcolor=color_cpu)
    ax1.grid(True, linestyle='--', alpha=0.6)

    # Y-Achse 2: Carbon Intensity (Rot)
    ax2 = ax1.twinx()  
    color_carbon = 'tab:red'
    ax2.set_ylabel('Carbon Intensity', color=color_carbon)
    
    # WICHTIG: Hier nutzen wir jetzt 'adjusted_time' anstelle von 'real_time'
    line2, = ax2.plot(df_log['adjusted_time'], df_log['carbon_intensity'], color=color_carbon, marker='o', label='Carbon Intensity', linewidth=2)
    ax2.tick_params(axis='y', labelcolor=color_carbon)

    # Legenden zusammenführen
    lines = [line1, line2]
    labels = [l.get_label() for l in lines]
    ax1.legend(lines, labels, loc='upper left')

    # Titel und Layout
    plt.title('CPU Auslastung und Carbon Intensity (Synchronisierter Startzeitpunkt)')
    fig.tight_layout()

    # Graph als Bilddatei speichern
    output_filename = 'cpu_carbon_synced_plot.png'
    plt.savefig(output_filename, dpi=300, bbox_inches='tight')
    print(f"Der Graph wurde erfolgreich als '{output_filename}' gespeichert!")

if __name__ == "__main__":
    main()