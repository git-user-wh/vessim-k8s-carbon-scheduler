

## 1. Clone and enter the project

```bash
git clone <YOUR_REPO_URL>
cd vessim-k8s-carbon-scheduler
cd services/besser_vessim_sim
```

## 2. Prerequisites

Install and verify:
- `kubectl`
- `docker`
- `python3` + `pip`
- `kind` (only if you want a local cluster)

Quick checks:

```bash
kubectl version --client
docker --version
python3 --version
```

## 3. Create a Python environment for the submit script

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r src/requirements.txt
```

## 4. Prepare a Kubernetes cluster

### Option A: local Kind cluster

```bash
kind create cluster --name volcano --config k8s/cluster_4_nodes.yaml
kubectl get nodes
```

Install Volcano:

```bash
kubectl apply -f https://raw.githubusercontent.com/volcano-sh/volcano/master/installer/volcano-development.yaml
kubectl -n volcano-system get pods
```

### Option B: existing cluster

Use your current context and ensure Volcano is already installed:

```bash
kubectl config current-context
kubectl get crd | grep -i volcano
```

## 5. Build the simulation image used by jobs

The Volcano job template uses `image: vessim-sim:dev`.

```bash
docker build -t vessim-sim:dev ./src
```

If using Kind, load the image into the cluster:

```bash
kind load docker-image vessim-sim:dev --name volcano
```

If using a remote cluster, push to a registry and update `k8s/volc_job.yaml` image field.

## 6. Ensure namespace and queue exist

Create namespace (if missing):

```bash
kubectl apply -f k8s/namespace.yaml
```

Create a Volcano queue (example):

```bash
cat <<'YAML' | kubectl apply -f -
apiVersion: scheduling.volcano.sh/v1beta1
kind: Queue
metadata:
  name: vessim-queue
spec:
  weight: 1
  reclaimable: true
  capability:
    cpu: "8"
    memory: "16Gi"
YAML

kubectl get queue
```

## 7. Configure sweep and job template

- Sweep grid: `src/conf/sweep/grid.yaml`
- Volcano job template: `k8s/volc_job.yaml`

Important checks:
- `k8s/volc_job.yaml` namespace is correct (default: `experiments`).
- Queue name is valid.
- Image name is reachable by cluster nodes.

## 8. Run multicall

From `services/besser_vessim_sim`:

```bash : without the --templae k8s/volc_job.yaml the jobs are put into the k8s queue
python3 src/volc_multicall.py --queue vessim-queue
```

Optional explicit paths:

```bash 
python3 src/volc_multicall.py \
  --grid src/conf/sweep/grid.yaml \
  --template k8s/volc_job.yaml \
  --queue vessim-queue
```

## 9. Monitor submitted jobs

```bash
kubectl get vcjob -n experiments / k8s queue
kubectl get jobs -n experiments  / vc queue
Onlye one of the commands will work depending on which queue the job has been put in.
Because it depends on the definition of the job yaml/template

kubectl get pods -n experiments -l vessim-run
```

Inspect one pod:

```bash
kubectl logs -n experiments <pod-name>
```

## 10. Troubleshooting

- `ImagePullBackOff`: image not loaded/pushed correctly.
- `queue not found`: create queue and pass correct `--queue` value.
- `kubectl create failed`: check namespace/RBAC and template validity.
- Jobs pending forever: check Volcano scheduler and queue capacity.
