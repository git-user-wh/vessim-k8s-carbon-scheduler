python3 fill_queue.py --namespace dev --queue test --count 30 --name-prefix testjob --sleep 0.1

kubectl -n dev get jobs.batch.volcano.sh

kubectl -n dev delete vcjob -l '' --all
kubectl -n dev delete vcjob --selector=volcano.sh/job-name