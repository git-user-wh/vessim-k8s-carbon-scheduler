


docker build --no-cache -t vessim:grundlage .
docker run --rm vessim:grundlage

docker build --no-cache -t vessim:runner -f sim_runner/Dockerfile .

#Zum lokalen Testen output sollte bei /tmp/vessim-out
mkdir -p /tmp/vessim-out
docker run --rm -v "$(pwd)/sim_runner/config.yaml:/config/config.yaml:ro"   -v "/tmp/vessim-out:/out"   vessim:runner   --config /config/config.yaml --output /out











kind get clusters

kind create clusters #wenn es keine clusters gibt

#Testen der Verbindung 
kubectl config current-context
kubectl get nodes 

kubectl apply -f k8sstuff/namespace.yaml
#Testen des Namespace
kubectl get ns vessim

#configmap erstellen
kubectl delete configmap vessim-run-config -n vessim --ignore-not-found
kubectl create configmap vessim-run-config -n vessim --from-file=config.yaml=sim_runner/config.yaml
#configmap testen
kubectl describe configmap vessim-run-config -n vessim

#durchfuehren
kubectl delete job vessim-run-poc -n vessim --ignore-not-found
kubectl apply -f k8sstuff/vessim-job.yaml

#beobachten
kubectl get pods -n vessim -w





