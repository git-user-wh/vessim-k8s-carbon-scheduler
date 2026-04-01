kubectl get vcjob -n dev | grep Completed | awk '{print $1}' | xargs -I {} 
kubectl delete vcjob --all -n dev
kubectl delete vcjob {} -n dev

Every 1.0s: kubectl get queue test -o jsonpath="{.spec.capability.cpu}{\"\n\"}" 

kubectl port-forward -n dev svc/prometheus-stack-kube-prom-prometheus 9090:9090
kubectl -n dev port-forward svc/prometheus-stack-grafana 3000:80

kubectl delete deployment queuepatcher -n carbon-scheduler
kubectl get queues
kubectl patch queue test --type=merge -p '{"spec": {"capability": {"cpu": "0"}}}'
python3 fill_queue.py --namespace dev --queue test --count 72 --duration 300
python3 queue_monitor.py --namespace dev --outfile job_monitor_log.csv

kubectl apply -f queuepatcher.yaml

kubectl apply -f queuepatcher.yaml

kubectl logs -f deployment/queuepatcher -n carbon-scheduler

kubectl get pods -n carbon-scheduler

kubectl cp carbon-scheduler/<name-deines-queuepatcher-pods>:/app/scheduler_log.csv ./scheduler_log.csv

http://localhost:9090/api/v1/query_range?query=1-(sum(rate(node_cpu_seconds_total{instance='172.19.0.4:9100',mode='idle'}[1m]))/sum(rate(node_cpu_seconds_total{instance='172.19.0.4:9100'}[1m])))&start=2026-03-29T21:00:00Z&end=2026-03-29T22:25:00Z&step=15s

http://localhost:9090/api/v1/query_range?query=1-(sum(rate(node_cpu_seconds_total{instance='172.19.0.3:9100',mode='idle'}[1m]))/sum(rate(node_cpu_seconds_total{instance='172.19.0.3:9100'}[1m])))&start=2026-03-30T19:15:00Z&end=2026-03-30T20:45:00Z&step=15s