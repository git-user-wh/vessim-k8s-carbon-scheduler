kubectl get queues

python3 queue_patcher_service.py --db vessim.db --queue test --max-cpu 8

watch -n 1 'kubectl get queue test -o jsonpath="{.spec.capability.cpu}{\"\n\"}"'
watch -n 2 'kubectl describe queue test | sed -n "/Spec:/,/Status:/p"'
kubectl get events --sort-by=.metadata.creationTimestamp | tail -n 50

