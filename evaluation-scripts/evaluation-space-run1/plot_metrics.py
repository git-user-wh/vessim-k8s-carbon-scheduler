import json
import pandas as pd
import matplotlib.pyplot as plt

def main():
    # 1. CPU-Daten aus der JSON-Datei laden
    with open('real_cpu_usage.json', 'r') as f:
        cpu_json = json.load(f)
    
    # Werte extrahieren (Liste von [timestamp, "value"])
    # Wir nehmen an, dass es nur einen result-Eintrag gibt.
    cpu_values = cpu_json['data']['result'][0]['values']
    
    # In einen Pandas DataFrame konvertieren
    df_cpu = pd.DataFrame(cpu_values, columns=['timestamp', 'cpu_usage'])
    # Unix-Timestamps in lesbare Datum/Zeit-Objekte umwandeln (Sekunden)
    df_cpu['timestamp'] = pd.to_datetime(df_cpu['timestamp'], unit='s')
    # CPU-Werte von Strings in Float (Dezimalzahlen) umwandeln
    df_cpu['cpu_usage'] = df_cpu['cpu_usage'].astype(float)

    # 2. Scheduler Log aus der CSV-Datei laden
    df_log = pd.read_csv('scheduler_log.csv')
    # Die Spalte 'real_time' als Datum/Zeit interpretieren
    df_log['real_time'] = pd.to_datetime(df_log['real_time'])

    # 3. Plotten der Daten
    fig, ax1 = plt.subplots(figsize=(12, 6))

    # X-Achse
    ax1.set_xlabel('Zeit (real_time)')

    # Y-Achse 1: CPU Auslastung (Blau)
    color_cpu = 'tab:blue'
    ax1.set_ylabel('CPU Auslastung', color=color_cpu)
    line1, = ax1.plot(df_cpu['timestamp'], df_cpu['cpu_usage'], color=color_cpu, label='CPU Auslastung', linewidth=2)
    ax1.tick_params(axis='y', labelcolor=color_cpu)
    
    # Raster für bessere Lesbarkeit
    ax1.grid(True, linestyle='--', alpha=0.6)

    # Y-Achse 2: Carbon Intensity (Rot) - Teilt sich die gleiche X-Achse
    ax2 = ax1.twinx()  
    color_carbon = 'tab:red'
    ax2.set_ylabel('Carbon Intensity', color=color_carbon)
    # Hier fügen wir Marker (Punkte) hinzu, da es vermutlich weniger CSV-Einträge gibt als CPU-Werte
    line2, = ax2.plot(df_log['real_time'], df_log['carbon_intensity'], color=color_carbon, marker='o', label='Carbon Intensity', linewidth=2)
    ax2.tick_params(axis='y', labelcolor=color_carbon)

    # Legenden zusammenführen
    lines = [line1, line2]
    labels = [l.get_label() for l in lines]
    ax1.legend(lines, labels, loc='upper left')

    # Titel und Layout
    plt.title('CPU Auslastung und Carbon Intensity über die Zeit')
    fig.tight_layout() # Stellt sicher, dass die Achsenbeschriftungen nicht abgeschnitten werden

# Graph als Bilddatei speichern (dpi=300 für gute Qualität)
    plt.savefig('cpu_carbon_plot.png', dpi=300, bbox_inches='tight')
    print("Der Graph wurde erfolgreich als 'cpu_carbon_plot.png' gespeichert!")

if __name__ == "__main__":
    main()