#!/usr/bin/env python3
import argparse
from kubernetes import client, config
from kubernetes.client.rest import ApiException


def build_queue_body(name: str, weight: int, cpu_cap: str | None):
    body = {
        "apiVersion": "scheduling.volcano.sh/v1beta1",
        "kind": "Queue",
        "metadata": {"name": name},
        "spec": {
            "weight": weight,
        },
    }

    # Optional: capability/cpu, damit du auf einem 1-node-cluster leicht "Stau" erzeugen kannst
    # (z.B. cpu_cap="1" -> Queue darf max 1 CPU verbrauchen)
    if cpu_cap is not None:
        body["spec"]["capability"] = {"cpu": str(cpu_cap)}

    return body


def main():
    ap = argparse.ArgumentParser(description="Create a Volcano Queue")
    ap.add_argument("--name", required=True, help="Queue name, e.g. test")
    ap.add_argument("--weight", type=int, default=1, help="Queue weight (default: 1)")
    ap.add_argument("--cpu-cap", default=None, help="Optional CPU capability, e.g. 1 or 2")
    args = ap.parse_args()

    # Works in-cluster or with ~/.kube/config
    try:
        config.load_incluster_config()
    except config.ConfigException:
        config.load_kube_config()

    co = client.CustomObjectsApi()

    group = "scheduling.volcano.sh"
    version = "v1beta1"
    plural = "queues"

    body = build_queue_body(args.name, args.weight, args.cpu_cap)

    try:
        # Queue ist cluster-scoped
        created = co.create_cluster_custom_object(
            group=group, version=version, plural=plural, body=body
        )
        print(f"created queue: {created.get('metadata', {}).get('name', args.name)}")
    except ApiException as e:
        if e.status == 409:
            print(f"queue already exists: {args.name}")
            return
        raise


if __name__ == "__main__":
    main()
