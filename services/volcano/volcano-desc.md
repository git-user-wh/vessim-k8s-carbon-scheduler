# Volcano für unseren Usecase

## Was ist Volcano?
Volcano ist ein Batch-Scheduler für Kubernetes. Er ist dafür gedacht, viele kurzlebige Jobs (Batchjobs) zu verwalten, zu priorisieren und fair auf Ressourcen zu planen. Er ergänzt den normalen Kubernetes-Scheduler, statt ihn zu ersetzen.

In unserem Setup laufen dauerhaft normale Deployments (Services, Controller, etc.). Volcano nutzt dann die **Restressourcen** im Cluster, um Batchjobs “daneben” auszuführen, ohne die Langzeit-Workloads bewusst zu verdrängen (außer man konfiguriert das extra).

## Warum passt Volcano gut zu “Restressourcen + Batchjobs”?
- **Queues**: Batchjobs landen in Warteschlangen mit eigenen Regeln.
- **Prioritäten & Fairness**: Jobs können nach Gewichtung, Reihenfolge und Fair-Share geplant werden.
- **Gang-Scheduling**: Für verteilte Jobs kann Volcano sicherstellen, dass ein Job nur startet, wenn genug Ressourcen für alle Teile da sind.
- **Policies**: z.B. Preemption, Enqueue-Strategien, Limits pro Queue.

Für uns ist wichtig: Volcano kann Batchjobs sauber separieren, während Deployments weiter vom normalen Scheduler laufen.

---

# Wie Scheduling in Volcano grob funktioniert

## Bausteine
- **Queue**: Logische Warteschlange für Jobs (z.B. `green-batch`, `urgent-batch`).
- **PodGroup**: Gruppiert Pods eines Jobs (wichtig für Gang-Scheduling).
- **Volcano Scheduler**: Beobachtet pending PodGroups und versucht sie zu platzieren.
- **Plugins**: Filter/Score/Bind-Logik ist plugin-basiert (ähnlich wie kube-scheduler), z.B. für Fairness, Priorität, Node-Scoring.

## Ablauf vereinfacht
1. Jobs werden erstellt und landen (über Labels/Spec) in einer Queue.
2. Volcano sammelt pending PodGroups.
3. Er entscheidet *welche Queue / welcher Job* als nächstes drankommt (Queue-Policy + Fairness + Priorität).
4. Dann wird pro Pod ein Node gesucht (Filter), und Kandidaten werden bewertet (Score).
5. Wenn Gang-Scheduling aktiv ist: nur wenn genug Nodes/Plätze für die ganze Gruppe da sind, wird gebunden (Bind).
6. Ergebnis: Pods gehen in `Running`.

---

# “Green Windows” Ansatz: Scheduling steuern ohne Volcano neu zu bauen

## Ziel
Wir wollen **nicht** Volcano komplett ersetzen. Stattdessen wollen wir Volcano so steuern, dass **verschiebbare Jobs** bevorzugt in “grünen” Zeitfenstern laufen und in “schlechten” Zeitfenstern gebremst werden.

Das machen wir, indem wir **periodisch die effektive Kapazität pro Queue** anpassen:
- In grünen Phasen: Queue bekommt mehr Kapazität → mehr Jobs dürfen starten.
- In schlechten Phasen: Queue bekommt weniger/0 Kapazität → Jobs bleiben pending (außer “urgent”).

---

# Plan: Eigener Controller, der periodisch Queue-Kapazitäten anpasst

## Komponenten
### 1) Green-Metrics Service (existiert bei uns schon / kommt aus Vessim)
Liefert:
- aktueller “Grün-Score” (z.B. CO₂/kWh, Anteil Erneuerbare, Netzfaktor, Batterie-SoC)
- optional Forecast (n Minuten/Stunden)
- optional pro “Power Domain” / pro Node-Gruppe (verschiedene Stromnetze)

### 2) Green Capacity Controller (neu)
Ein kleiner Service/Controller im Cluster (Deployment), der:
- alle X Sekunden/Minuten die aktuellen Werte + Forecast liest
- daraus ein “allowed capacity budget” für die nächsten Minuten berechnet
- die Volcano Queue(s) aktualisiert

## Was genau wird angepasst?
Pragmatischer Ansatz (ohne tief in Volcano-Code zu gehen):
- **Queue `capability` / `quota`** (je nach verwendeter Volcano-Version/CRD-Feld) auf CPU/Memory/GPU Budgets setzen
- Alternativ/zusätzlich:
  - Queue-**weight** (Fair-Share Gewichtung) hoch/runter
  - getrennte Queues: `green-flex` (verschiebbar) vs `urgent` (nicht verschiebbar)

**Idee:** `urgent` bleibt immer >0, `green-flex` wird dynamisch gedrosselt.