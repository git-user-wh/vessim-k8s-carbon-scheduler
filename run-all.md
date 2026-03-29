setup kubernetes kluster with all dependency services needed
```bash
kubectl create namespace dev
```
Prometheus and kepler only needed if you want to start a SIL simualtion as a digital twin approach.
prometheus-stack includes a prometheus db and a graphana interface wich can display kepler metrics
```bash
helm install prometheus-stack \
  oci://ghcr.io/prometheus-community/charts/kube-prometheus-stack \
  --namespace dev \
  --values ./services/kube-prometheus-stack/values.yaml
```
kepler service exports cpu data from cluster into prometheus db
```bash
helm install kepler oci://quay.io/sustainable_computing_io/charts/kepler \
  --version 0.11.1 \
  --namespace dev \
  --values ./services/kepler/values.yaml \
  --set env.KEPLER_FAKE_CPU_METER=true
```
now you need to run this command

```bash
kubectl get configmap kepler -n dev -o yaml > kepler-config-from-cluster.yaml
```

check out the resulting file and copy it to ./services/kepler/kepler-config.yaml
but change the enabled: false to
    dev:
      fake-cpu-meter:
        enabled: true

in the config.yaml

```bash
kubectl apply -f ./services/kepler/kepler-config.yaml
```
now wait for all the pods of kepler to restart

now installing volcano wich will be our ephemeral job queue and is a core component
```bash
helm repo add volcano-sh https://volcano-sh.github.io/helm-charts
helm repo update

# Install Volcano in its own namespace
helm install volcano volcano-sh/volcano -n volcano-system --create-namespace
```

```bash
kubectl apply -f - <<'YAML'
apiVersion: scheduling.volcano.sh/v1beta1
kind: Queue
metadata:
  name: test
spec:
  weight: 1
  capability:
    cpu: "1"
YAML
```

We chose mysql as our simulation result db, there are for sure better option then using a complete relational db here but for a proof of concept it is enough we chose it because we are familiar with it and the databse connenction is easy to implement. The simulation db is a core component and needs to be installed.

```bash
kubectl -n dev create secret generic mysql-root \
  --from-literal=MYSQL_ROOT_PASSWORD='strong-Password123'
```

```bash
kubectl apply -f ./services/mysql/mysql.yaml
```
Now we build and deploy the necessairy docker images to use the multicall client.
cd services/multicall-sim/

docker build -t vessim-sim:dev ./src
in the services/multicall-sim/k8s/volc_job.yaml adjust the env to fit your database, where you want the simulation results to be saved
              env:
                - name: MYSQL_HOST
                  value: "mysql.dev.svc.cluster.local" # <- WICHTIG: .dev. 
                - name: MYSQL_DATABASE
                  value: "metrics"
                - name: MYSQL_PASSWORD
                  value: "strong-Password123"

Now you can invoce a multicall like this, adjust queue to match the volcano queue name the simulations should run in

python3 src/volc_multicall.py --queue test

you can monitor the simulatons and view their logs like this
kubectl get vcjob -n experiments
# Ersetze die ID mit einer aus dem vorherigen Schritt
kubectl describe vcjob vessim-single-run-n8rp8 -n experiments
kubectl get pods -n experiments
kubectl logs <HIER_POD_NAME_EINTRAGEN> -n experiments

In the database each simulation run logs their results in a seperate table in the db

Nnow the sheduler wich functions as a simple capacity patcher for the volcano queue

build its image

docker build -t queuepatcher:0.1 .

deploy into kubernetes adjust in queuepatcher.yaml
to match your database connection
stringData:
  MYSQL_HOST: "mysql.dev.svc.cluster.local"
  MYSQL_PORT: "3306"
  MYSQL_USER: "root"
  MYSQL_PASSWORD: "strong-Password123"
  MYSQL_DATABASE: "metrics"

adjust to match your needs 
            - "--table" # the table with the sim results you want the sheduler to use for its calculation
            - "vessim_single_run_287nq_sim_0"
            - "--queue"
            - "test" # the volcano queue you want to adjust the capacity of
            - "--max-cpu"
            - "8" # set this to the value the sheduler should scale the queue up to at most
            - "--start" # start time stamp of simulation results the sheduler will consider
            - "2022-01-01 00:00:00"
            - "--end" # end time stamp ---
            - "2022-01-01 00:09:00"
            - "--step-seconds" # the step size the sheduler will fetch the next closest simulation result redo its calculation and adjust the queue capacity
            - "60"
            # optional:

kubectl apply -f queuepatcher.yaml