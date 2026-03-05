#!/usr/bin/env python3
from __future__ import annotations

import itertools
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List

import yaml


@dataclass
class RunDefinition:
    run_id: str
    overrides: List[str]


def load_grid(grid_path: str | Path) -> Dict[str, List[Any]]:
    grid_path = Path(grid_path)
    data = yaml.safe_load(grid_path.read_text(encoding="utf-8"))
    grid = data["grid"]  # expects top-level "grid"
    return {k: (v if isinstance(v, list) else [v]) for k, v in grid.items()}


def build_run_definitions(grid: Dict[str, List[Any]]) -> List[RunDefinition]:
    keys = list(grid.keys())
    runs: List[RunDefinition] = []
    for i, combo in enumerate(itertools.product(*[grid[k] for k in keys])):
        overrides = [f"{k}={v}" for k, v in zip(keys, combo)]
        runs.append(RunDefinition(run_id=f"run-{i:04d}", overrides=overrides))
    return runs


def submit_one_job(template: Dict[str, Any], run: RunDefinition) -> None:
    # inject label for easier filtering
    template.setdefault("metadata", {}).setdefault(
        "labels", {})["vessim-run"] = run.run_id
    template.setdefault("spec", {}).setdefault("template", {}).setdefault(
        "metadata", {}).setdefault("labels", {})["vessim-run"] = run.run_id

    # inject hydra overrides into the container args
    template["spec"]["template"]["spec"]["containers"][0]["args"] = run.overrides

    # submit
    job_yaml = yaml.safe_dump(template, sort_keys=False).encode("utf-8")
    subprocess.run(["kubectl", "create", "-f", "-"],
                   input=job_yaml, check=False)


def main() -> None:
    grid = load_grid("src/conf/sweep/grid.yaml")
    runs = build_run_definitions(grid)

    print(f"Planned runs: {len(runs)}")
    for r in runs:
        print(r.run_id, r.overrides)

    template_text = Path("k8s/jobs.yaml").read_text(encoding="utf-8")

    for r in runs:
        # reload template fresh each time (so we don't carry mutations over)
        template = yaml.safe_load(template_text)
        print("Submitting:", r.run_id)
        submit_one_job(template, r)


if __name__ == "__main__":
    main()
