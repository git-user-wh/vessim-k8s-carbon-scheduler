# starting kepler on dev k8s cluster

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

check out the resulting file and copy the metadata.resourceVersion to the ./services/kepler/kepler-config.yaml, then run

```bash
kubectl apply -f ./services/kepler/kepler-config.yaml
```
now wait for all the pods of kepler to restart

## other useful commands

```bash

kubectl get configmap kepler -n dev -o yaml > kepler-config.yaml

kubectl get pods -n dev -l app.kubernetes.io/name=kepler -o wide

kubectl apply -f ./services/kepler/kepler-config.yaml

uninstall with

helm uninstall kepler -n dev

```