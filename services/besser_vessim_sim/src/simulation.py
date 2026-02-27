import os
import time
from pathlib import Path

import hydra
import vessim as vs
from hydra.utils import get_original_cwd
from omegaconf import DictConfig, OmegaConf


@hydra.main(config_path="conf", config_name="default_config", version_base=None)
def main(cfg: DictConfig) -> None:
    print(OmegaConf.to_yaml(cfg))
    sim(cfg.sim_start, cfg.step_size, cfg.duration_seconds, cfg.load_w, cfg.solar_w,
        cfg.battery.capacity_wh, cfg.battery.initial_soc, cfg.battery.min_soc)


def sim(cstart, cstep, cdur, cload, csolar, cbat_cap, cbat_init, cbat_soc):
    run_id = os.environ.get("VESSIM_RUN_ID") or "run-unknown"
    out_dir = Path(get_original_cwd()) / "outputs" / "vessim" / run_id
    out_dir.mkdir(parents=True, exist_ok=True)

    env = vs.Environment(
        sim_start=cstart,
        step_size=cstep,  # seconds
    )

    load = vs.Actor(
        name="load",
        signal=vs.StaticSignal(cload),  # W
    )

    solar = vs.Actor(
        name="solar",
        signal=vs.StaticSignal(csolar),  # W
    )

    battery = vs.SimpleBattery(
        capacity=cbat_cap,      # Wh
        initial_soc=cbat_init,
        min_soc=cbat_soc,
    )

    microgrid = env.add_microgrid(
        name="microgrid-1",
        actors=[load, solar],
        storage=battery,
        grid_signals={},
    )
    monitor = vs.Monitor(microgrids=[microgrid],
                         outfile=str(out_dir / "results.csv"))
    env.add_controller(monitor)
    time.sleep(30)

    env.run(until=cdur)

    print("Simulation ist fertig:", microgrid.name)


if __name__ == "__main__":
    main()
