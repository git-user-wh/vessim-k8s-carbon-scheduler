kubectl apply -f - <<'YAML'
apiVersion: scheduling.volcano.sh/v1beta1
kind: Queue
metadata:
  name: test
spec:
  weight: 1
YAML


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


kubectl patch queue.scheduling.volcano.sh test --type merge -p \
'{"spec":{"capability":{"cpu":"2"}}}'
