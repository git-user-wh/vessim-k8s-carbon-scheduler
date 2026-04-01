#!/usr/bin/env python3
import argparse
import time
from kubernetes import client, config
from kubernetes.client.rest import ApiException


def vcjob_body(name: str, namespace: str, queue: str, cpu_request: str, cpu_limit: str, duration: int):
    # Dynamischer busy loop basierend auf der duration
    cmd = [
        "sh", "-c",
        f"""
        echo "start $(date -Iseconds)";
        end=$(( $(date +%s) + {duration} ));
        while [ $(date +%s) -lt "$end" ]; do :; done;
        echo "done $(date -Iseconds)";
        """
    ]

    # Hard kill timeout: Job-Dauer + 5 Minuten Puffer für Startverzögerungen
    timeout_seconds = duration + 300 

    return {
        "apiVersion": "batch.volcano.sh/v1alpha1",
        "kind": "Job",
        "metadata": {
            "name": name,
            "namespace": namespace,
        },
        "spec": {
            "queue": queue,
            "minAvailable": 1,
            "activeDeadlineSeconds": timeout_seconds,
            "tasks": [
                {
                    "name": "task",
                    "replicas": 1,
                    "template": {
                        "spec": {
                            "restartPolicy": "Never",
                            "containers": [
                                {
                                    "name": "worker",
                                    "image": "busybox:1.36",
                                    "command": cmd,
                                    "resources": {
                                        "requests": {"cpu": cpu_request},
                                        "limits": {"cpu": cpu_limit},
                                    },
                                }
                            ],
                        }
                    },
                }
            ],
        },
    }


def main():
    ap = argparse.ArgumentParser(description="Fill a Volcano queue with jobs for a ~45 min run on 8 CPUs.")
    ap.add_argument("--namespace", default="dev")
    ap.add_argument("--queue", default="test")
    # Count auf 72 erhöht für ~45 Minuten bei 8 CPUs und 5 Min pro Job
    ap.add_argument("--count", type=int, default=72)
    ap.add_argument("--name-prefix", default="qtest")
    ap.add_argument("--cpu-request", default="1")
    ap.add_argument("--cpu-limit", default="1")
    # Neue Parameter für flexible Job-Dauer
    ap.add_argument("--duration", type=int, default=300, help="Job duration in seconds (default: 300s = 5m)")
    ap.add_argument("--sleep", type=float, default=0.0, help="sleep seconds between creates (avoid API bursts)")
    args = ap.parse_args()

    try:
        config.load_incluster_config()
    except config.ConfigException:
        config.load_kube_config()

    co = client.CustomObjectsApi()

    group = "batch.volcano.sh"
    version = "v1alpha1"
    plural = "jobs"

    created = 0
    for i in range(1, args.count + 1):
        name = f"{args.name_prefix}-{i}"
        body = vcjob_body(name, args.namespace, args.queue, args.cpu_request, args.cpu_limit, args.duration)

        try:
            co.create_namespaced_custom_object(
                group=group, version=version, namespace=args.namespace, plural=plural, body=body
            )
            print(f"created vcjob: {args.namespace}/{name} (queue={args.queue}, duration={args.duration}s)")
            created += 1
        except ApiException as e:
            if e.status == 409:
                print(f"exists, skipping: {args.namespace}/{name}")
            else:
                raise

        if args.sleep > 0:
            time.sleep(args.sleep)

    print(f"done. created={created}, requested={args.count}")


if __name__ == "__main__":
    main()