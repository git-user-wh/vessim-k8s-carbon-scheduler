
upgrade the prometheus stack with new config for monitoring

```bash
helm upgrade --install prometheus-stack \
  oci://ghcr.io/prometheus-community/charts/kube-prometheus-stack \
  --namespace dev \
  --values ./services/kube-prometheus-stack/values.yaml
```
get admin password

```bash
kubectl --namespace dev get secret prometheus-stack-grafana \
  -o jsonpath="{.data.admin-password}" | base64 --decode; echo
```

9i1dk7GOkVLYIXR7sf1VWyOFGSOayEy5fvRFmBsM


kubectl -n dev port-forward svc/prometheus-stack-grafana 3000:80

kubectl get secret --namespace dev prometheus-stack-grafana -o jsonpath="{.data.admin-password}" | base64 --decode ; echo