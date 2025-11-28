## starting kube-prometheus-stack on dev k8s cluster


```bash
helm install prometheus-stack \
  oci://ghcr.io/prometheus-community/charts/kube-prometheus-stack \
  --namespace dev \
  --values ./services/kube-prometheus-stack/values.yaml
```
check if everything is running

```bash
kubectl --namespace dev get pods -l "release=prometheus-stack"
```

```bash
kubectl get prometheus -n dev
```