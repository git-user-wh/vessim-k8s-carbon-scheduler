#!/usr/bin/env python3
from __future__ import annotations

import argparse
import itertools
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import yaml


@dataclass
class RunDefinition:
    run_id: str
    overrides: List[str]


def grid_laden(grid_path):
    """"
    Grid daten  werden aus der yaml ausgelesen
    """
    grid_path = Path(grid_path)
    data = yaml.safe_load(grid_path.read_text(encoding="utf-8"))
    grid = data["grid"]
    return {k: (v if isinstance(v, list) else [v]) for k, v in grid.items()}


def permutationen(grid):
    """"
    Aus der yaml , die mehrere Wert pro Zeile enthalten kann, werden alle moeglichen 
    Permutationen in eine Liste gepackt
    """
    keys = list(grid.keys())
    runs: List[RunDefinition] = []
    for i, combo in enumerate(itertools.product(*[grid[k] for k in keys])):
        overrides = [f"{k}={v}" for k, v in zip(keys, combo)]
        runs.append(RunDefinition(run_id=f"run-{i:04d}", overrides=overrides))
    return runs


def job_check(template):
    """"
    Ueberprueft dass es sich um einen volcano job handelt
    """
    api_version = str(template.get("apiVersion", ""))
    kind = str(template.get("kind", ""))
    return api_version.startswith("batch.volcano.sh/") and kind == "Job"


# die folgenden Funktionen wurden mithilfe von KI erstellt
# Die Funkitonen machen aber nichts anders als Command Line Befehle ausfuehren, die man somit hier
# durch einen Befehl ausfuehren kann.

def ensure_dict_path(root, *keys):
    cur: Dict[str, Any] = root
    for k in keys:
        nxt = cur.get(k)
        if not isinstance(nxt, dict):
            nxt = {}
            cur[k] = nxt
        cur = nxt
    return cur


def find_container_spec_in_volcano_job(template):
    """
    """
    spec = template.get("spec")
    if not isinstance(spec, dict):
        raise KeyError("Volcano Job missing 'spec' dict")

    tasks = spec.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        raise KeyError("Volcano Job missing 'spec.tasks' list")

    chosen_task = None
    for t in tasks:
        if isinstance(t, dict) and t.get("name") == "sim":
            chosen_task = t
            break
    if chosen_task is None:
        chosen_task = tasks[0]
    if not isinstance(chosen_task, dict):
        raise KeyError("Volcano Job task is not a dict")

    pod_template = chosen_task.get("template")
    if not isinstance(pod_template, dict):
        raise KeyError("Volcano Job task missing 'template' dict")

    pod_spec = pod_template.get("spec")
    if not isinstance(pod_spec, dict):
        raise KeyError("Volcano Job task template missing 'spec' dict")

    containers = pod_spec.get("containers")
    if not isinstance(containers, list) or not containers:
        raise KeyError("Volcano Job pod spec missing 'containers' list")

    c0 = containers[0]
    if not isinstance(c0, dict):
        raise KeyError("First container spec is not a dict")

    return pod_template, c0


def find_container_spec_in_k8s_job(template: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Returns (pod_template, container0) for a Kubernetes batch/v1 Job.
    """
    pod_template = template["spec"]["template"]
    pod_spec = pod_template["spec"]
    c0 = pod_spec["containers"][0]
    return pod_template, c0


def inject_queue(template: Dict[str, Any], queue_name: str) -> None:
    """
    - VolcanoJob: sets spec.queue and spec.schedulerName=volcano (if not already set)
    - K8s Job: sets pod schedulerName=volcano and queue-name annotation
    """
    if job_check(template):
        spec = ensure_dict_path(template, "spec")
        spec["queue"] = queue_name
        spec.setdefault("schedulerName", "volcano")
        return

    pod_template_md = ensure_dict_path(
        template, "spec", "template", "metadata")
    ann = pod_template_md.setdefault("annotations", {})
    if not isinstance(ann, dict):
        ann = {}
        pod_template_md["annotations"] = ann
    ann["scheduling.volcano.sh/queue-name"] = queue_name

    pod_spec = ensure_dict_path(template, "spec", "template", "spec")
    pod_spec["schedulerName"] = "volcano"


def ensure_namespace_exists(ns: str) -> None:
    if not ns:
        return
    cp = subprocess.run(["kubectl", "get", "ns", ns], check=False)
    if cp.returncode == 0:
        return
    subprocess.run(["kubectl", "create", "ns", ns], check=False)


def submit_one_job(template: Dict[str, Any], run: RunDefinition, queue_name: Optional[str]) -> None:
    ensure_dict_path(template, "metadata").setdefault(
        "labels", {})["vessim-run"] = run.run_id

    ns = str(ensure_dict_path(template, "metadata").get("namespace") or "")
    if ns:
        ensure_namespace_exists(ns)

    md = ensure_dict_path(template, "metadata")
    if "generateName" not in md:
        base = str(md.get("name") or "vessim-run")
        md.pop("name", None)
        md["generateName"] = f"{base}-"

    if queue_name:
        inject_queue(template, queue_name)

    if job_check(template):
        pod_template, c0 = find_container_spec_in_volcano_job(template)
        ensure_dict_path(pod_template, "metadata").setdefault(
            "labels", {})["vessim-run"] = run.run_id
        c0["args"] = run.overrides
    else:
        pod_template, c0 = find_container_spec_in_k8s_job(template)
        ensure_dict_path(pod_template, "metadata").setdefault(
            "labels", {})["vessim-run"] = run.run_id
        c0["args"] = run.overrides
    job_yaml = yaml.safe_dump(template, sort_keys=False).encode("utf-8")
    cp = subprocess.run(["kubectl", "create", "-f", "-"],
                        input=job_yaml, check=False)
    if cp.returncode != 0:
        print(
            f"[warn] kubectl create failed for {run.run_id} (exit {cp.returncode})")


def main() -> None:
    """
    anhand der grim und template yaml wird fue jede permutation ein job in die volcano queue gepackt.
    """
    ap = argparse.ArgumentParser(
        description="Multicall fuer die Volcano Queue.")
    ap.add_argument("--grid", default="src/conf/sweep/grid.yaml",
                    help="Path to grid.yaml")
    ap.add_argument("--template", default="k8s/volc_job.yaml",
                    help="Path to the job template YAML")
    ap.add_argument("--queue", default=None,
                    help="Name der Volcano queue  sie muss schon existieren")

    args = ap.parse_args()

    grid = grid_laden(args.grid)
    runs = permutationen(grid)

    print(f"Simulation Nr : {len(runs)}")
    for r in runs:
        print(r.run_id, r.overrides)

    template_text = Path(args.template).read_text(encoding="utf-8")

    for r in runs:
        template = yaml.safe_load(template_text)
        print("Gesendet:", r.run_id)
        submit_one_job(template, r, args.queue)


if __name__ == "__main__":
    main()
