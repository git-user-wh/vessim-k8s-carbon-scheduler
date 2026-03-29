
# Carbon-Aware Kubernetes Queue Scheduler
Diese Anleitung beschreibt, wie der Queue Scheduler gebaut und auf einem Kubernetes Cluster deployed wird.

Der Scheduler liest Energiezustände aus einer MySQL Datenbank und passt dynamisch die CPU-Kapazität einer Volcano Queue an.

---

# Voraussetzungen

Installiert auf dem lokalen System:

- Docker
- kubectl
- Python 3.11
- pip

Python Dependencies lokal (für Tests):

```bash
pip install mysql-connector-python
```

Kubernetes Cluster benötigt:

- Kubernetes Cluster
- Volcano Scheduler installiert
- MySQL im Cluster
- Namespace `dev` für Jobs
- Namespace `carbon-scheduler` für den Scheduler

---

# 1. MySQL im Cluster deployen

Secret erstellen:

```bash
kubectl -n dev create secret generic mysql-root \
  --from-literal=MYSQL_ROOT_PASSWORD='strong-Password123'
```

MySQL Deployment starten:

```bash
cd services/mysql
kubectl apply -f mysql.yaml
```

Port forward für lokalen Zugriff:

```bash
kubectl -n dev port-forward svc/mysql 3306:3306
```

---

# 2. Simulationsdaten in MySQL laden

Um CSV Daten in die Datenbank zu laden:

```bash
export MYSQL_HOST=127.0.0.1
export MYSQL_PORT=3306
export MYSQL_USER=root
export MYSQL_PASSWORD=strong-Password123
export MYSQL_DATABASE=vessim
```

CSV importieren:

```bash
python3 csv_to_mysql.py \
  --csv data.csv \
  --table vessim_results \
  --simulation-name mg_k8s_solar_run1
```

---

# 3. Volcano Queue prüfen

Queue anzeigen:

```bash
kubectl get queues
```

CPU Capacity beobachten:

```bash
watch -n 1 'kubectl get queue test -o jsonpath="{.spec.capability.cpu}{\"\n\"}"'
```

---

# 4. Testjobs in Queue erzeugen

Testjobs erstellen:

```bash
python3 fill_queue.py \
  --namespace dev \
  --queue test \
  --count 30 \
  --name-prefix testjob \
  --sleep 0.1
```

Jobs anzeigen:

```bash
kubectl -n dev get jobs.batch.volcano.sh
```

Jobs löschen:

```bash
kubectl -n dev delete vcjob -l '' --all
```

---

# 5. Scheduler lokal testen

SQLite Version:

```bash
python3 queue_patcher_service.py \
  --db vessim.db \
  --queue test \
  --max-cpu 8
```

MySQL Version:

```bash
python3 queue_patcher_service.py \
  --table vessim_results \
  --queue test \
  --max-cpu 8
```

---

# 6. Docker Image bauen

In den Scheduler Ordner wechseln:

```bash
cd services/sheduler
```

Image bauen:

```bash
docker build -t queuepatcher:0.1 .
```

Optional: Multi-arch Build

```bash
docker buildx build --platform linux/amd64,linux/arm64 -t queuepatcher:0.1 .
```

---

# 7. Scheduler auf Kubernetes deployen

Deployment anwenden:

```bash
kubectl apply -f queuepatcher.yaml
```

Pods prüfen:

```bash
kubectl -n carbon-scheduler get pods
```

Logs anzeigen:

```bash
kubectl -n carbon-scheduler logs -f deploy/queuepatcher
```

---

# 8. Scheduler stoppen oder neu starten

Scheduler stoppen:

```bash
kubectl -n carbon-scheduler scale deployment queuepatcher --replicas=0
```

Queue CPU manuell setzen:

```bash
kubectl patch queue.scheduling.volcano.sh test \
  --type merge \
  -p '{"spec":{"capability":{"cpu":"8"}}}'
```

Scheduler neu starten:

```bash
kubectl -n carbon-scheduler scale deployment queuepatcher --replicas=1
```

---

# 9. Debugging

Pod Logs:

```bash
kubectl -n carbon-scheduler logs deploy/queuepatcher
```

Pod Shell:

```bash
kubectl -n carbon-scheduler exec -it <pod-name> -- sh
```

---

# 10. Scheduler Verhalten beobachten

Queue CPU live anzeigen:

```bash
watch -n 1 'kubectl get queue test -o jsonpath="{.spec.capability.cpu}{\"\n\"}"'
```

Der Scheduler passt dynamisch an:

```
queue.spec.capability.cpu
```

basierend auf dem SOC Wert aus der Datenbank.

---

# Projektstruktur

```
services/
 ├─ mysql/
 │   └─ mysql.yaml
 │
 └─ sheduler/
     ├─ Dockerfile
     ├─ queuepatcher.yaml
     ├─ queue_patcher_service.py
     ├─ db_mysql.py
     └─ evaluator.py
```

---

# Benötigte Python Libraries

Im Container installiert:

```
mysql-connector-python
```

Optional lokal:

```
diagrams
graphviz
```

(nur für Architekturdiagramme, nicht für den Scheduler nötig)

---

# Ergebnis

Der Scheduler läuft im Kubernetes Cluster und passt dynamisch die CPU Kapazität der Volcano Queue an, basierend auf Energiezuständen aus der Simulation.