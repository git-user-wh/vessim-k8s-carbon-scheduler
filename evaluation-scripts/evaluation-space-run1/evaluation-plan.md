# Evaluierungsplan: Carbon-Aware Scheduling in Kubernetes

## 1. Zielsetzung
Quantifizierung der relativen CO2-Einsparungen und der Auswirkungen auf die Job Completion Time (JCT) durch den Einsatz eines Carbon-Aware Schedulers (Volcano) im Vergleich zum Standard-Kubernetes-Scheduling.

---

## 2. Versuchsaufbau & Umgebung
* **Infrastruktur:** Lokaler Docker Desktop `kind` Kubernetes-Cluster (8 vCPUs simuliert).
* **Workloads:** Synthetische CPU-Burner-Jobs (Image: `busybox:1.36`), die deterministisch CPU-Zeit beanspruchen.
* **Scheduler-Baseline:** Standard-Scheduling über Volcano Queue mit statischem Limit von 8 CPUs.
* **Carbon-Aware-Strategie:** 3-Level-Adjustment des Volcano Queue-Limits (zwischen 4 und 8 CPUs), gesteuert durch aktuelle Carbon Intensity (CI) Werte aus dem `wattime_caiso-north` Datensatz.

---

## 3. Datenmodellierung & Umrechnung (Linear Power Model)

Um die lokalen CPU-Metriken in reale Cloud-Szenarien zu übersetzen, wird die lokale Auslastung auf eine Referenz-Cloud-Instanz projiziert.

### Mathematisches Modell
1.  **Leistungsaufnahme:** `P(u) = P_idle + (P_max - P_idle) * u`
    *(wobei `u` die gemessene CPU-Auslastung von 0.0 bis 1.0 ist)*
2.  **Energie (kWh):** `E = (P(u) / 1000) * (Messintervall_in_Minuten / 60)`
3.  **Emissionen (gCO2eq):** `Total Carbon = E * Carbon_Intensity`

### 📋 TODOs: Literatur & Referenzwerte
- [ ] **Paper lesen & exzerpieren:** Fan, X., Weber, W. D., & Barroso, L. A. (2007). *"Power provisioning for a warehouse-sized computer."* (ISCA '07). 
  -> *Fokus: Begründung für die Genauigkeit des linearen Leistungsmodells heraussuchen.*
  *Lese-Link:* https://research.google.com/archive/power_provisioning.pdf
  *Zitier-Link:* https://dl.acm.org/doi/10.1145/1250662.1250665
- [ ] **Paper lesen & exzerpieren:** Barroso, L. A., & Hölzle, U. (2007). *"The case for energy-proportional computing."*
  -> *Fokus: Konzept von P_idle und Energy Proportionality verstehen.*
- [ ] **Paper lesen & exzerpieren:** Choochotkaew et al. (2023). *"Kepler: A Framework to Calculate the Energy Consumption of Containerized Applications."* (IEEE CLOUD). 
  -> *Fokus: Begründung, warum für heterogene Workloads Machine Learning nötig ist, das lineare Modell für unsere isolierten Jobs aber ausreicht.*
  *Zitier-Link:* https://ieeexplore.ieee.org/document/10254956
- [ ] **Referenz-Instanz definieren:** Eine 8-vCPU Cloud-Instanz (z.B. AWS `m5.2xlarge` oder GCP `e2-standard-8`) als Referenz auswählen.
- [ ] **P_idle und P_max recherchieren:** Werte für die gewählte Instanz heraussuchen (z. B. über das Cloud Carbon Footprint Projekt, SPECpower-Datenbank oder Teads Engineering Tech-Blogs). Werte im Skript eintragen.
https://github.com/cloud-carbon-footprint/ccf-coefficients/blob/main/output/coefficients-aws-use.csv
0	Graviton	0.4742621527777778	1.6929615162037037	129.77777777777777

---

## 4. Wissenschaftliche Begründungen (Für die Ausarbeitung)

Diese Argumente dienen zur Verteidigung des methodischen Aufbaus:

* **Verwendung synthetischer Workloads (Busybox):** Komplexe Applikationen (z.B. Webserver mit Datenbank) erzeugen Rauschen durch Netzwerk- oder I/O-Latenzen. Synthetische Microbenchmarks isolieren die CPU-Auslastung. Dadurch kann jede Veränderung im Lastprofil zu 100 % auf die Entscheidungen des Carbon-Aware Schedulers zurückgeführt werden.
* **Behandlung des Kubernetes-Overheads:** Die cgroup-Metriken erfassen nur die User-Workloads. Der statische Overhead der K8s-Control-Plane (Kubelet, Container-Runtime) wird in der Modellierung als Teil der Leerlaufleistung (`P_idle`) der simulierten Cloud-Instanz betrachtet. Da dieser Basis-Overhead bei der Baseline und der Carbon-Strategie identisch ist, kürzt er sich bei der Betrachtung der *relativen* prozentualen Ersparnis heraus.
* **Wahl des linearen Leistungsmodells:** Aktuelle Forschungen (z.B. Kepler) zeigen, dass in heterogenen Cloud-Umgebungen komplexe Machine-Learning-Modelle (wie XGBoost) nötig sind, um mikroarchitektonische Effekte wie Cache Misses abzubilden. Da unsere Evaluation jedoch auf deterministischen, synthetischen CPU-Burnern basiert, die kaum derartiges Rauschen erzeugen, ist das lineare Modell ausreichend präzise und verhindert eine unnötige Überkomplexität der Berechnungen.

---

## 5. Threats to Validity (Einschränkungen / Caveats)

In der Arbeit muss transparent gemacht werden, dass es sich um eine Projektion handelt. Folgende Limitierungen sind zu nennen:

* **Mobile vs. Server-Architektur:** Der Versuch lief auf einer Laptop-CPU. Diese sind auf schnelles Hoch- und Heruntertakten (Race-to-Sleep) sowie Akkuschonung optimiert. Server-CPUs (z.B. Intel Xeon, AMD EPYC) haben eine andere Kurve der Energieproportionalität, die für dauerhaften Durchsatz ausgelegt ist.
* **Thermal Throttling:** Im Gegensatz zu klimatisierten Cloud-Rechenzentren laufen Laptops bei Dauerlast schnell in thermische Limits und drosseln die CPU-Frequenz. Dies kann die Laufzeit (Makespan) der Jobs im lokalen Test künstlich verlängern.
* **Virtualisierungs-Overhead:** Die Verwendung von Docker Desktop nutzt eine leichtgewichtige Hintergrund-VM (Linux). Dies erzeugt ein minimal abweichendes Scheduling-Verhalten auf OS-Ebene im Vergleich zu einem nativen Bare-Metal-Linux-Node in der Cloud.
* **Ausfall von Kepler als Messinstrument unter Docker Desktop:** Das Kepler-Framework wurde als Teil der Gesamtarchitektur deployt. Allerdings konnte es in der Evaluation keine validen Messdaten liefern. Kepler erfordert für seine eBPF-Probes tiefgreifenden, nativen Kernel-Zugriff. In der stark abstrahierten und isolierten Linux-VM von Docker Desktop (macOS/Windows) funktioniert dies nicht fehlerfrei, was zu stark verfälschten Schätzwerten führte. Daher wurde auf das analytische Power Model zur Projektion der Auslastung zurückgegriffen.

---

## 6. Geplante Auswertung & Visualisierung

Folgende Metriken müssen grafisch aufbereitet werden:

- [ ] **Graph 1 (Verhalten):** Zeitachse. Überlagerung von Carbon Intensity (Kurve) und zugewiesenen CPUs (Treppenfunktion 4 vs. 8 Limit).
- [ ] **Graph 2 (Ergebnis):** Kumulierte CO2-Emissionen über Zeit (Baseline vs. Carbon-Aware).
- [ ] **Tabelle (Trade-Off):** Gegenüberstellung von "Eingesparten CO2-Emissionen in %" vs. "Verlängerung der Job Completion Time (JCT) in %".