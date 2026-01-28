import vessim as vs
import time
import hydra
from omegaconf import DictConfig, OmegaConf
from pathlib import Path


@hydra.main(config_path="conf", config_name="default_config", version_base=None)
def main(cfg: DictConfig) -> None:
    print(OmegaConf.to_yaml(cfg))
    sim(cfg.sim_start, cfg.step_size, cfg.duration_seconds, cfg.load_w, cfg.solar_w,
        cfg.battery.capacity_wh, cfg.battery.initial_soc, cfg.battery.min_soc)


def sim(cstart, cstep, cdur, cload, csolar, cbat_cap, cbat_init, cbat_soc):
    # (1) Environment
    env = vs.Environment(
        sim_start=cstart,
        step_size=cstep,  # seconds
    )

    # (3) Actor: constant load (negative = consumption)
    load = vs.Actor(
        name="load",
        signal=vs.StaticSignal(cload),  # W
    )

    # (4) Actor: constant solar production (positive = generation)
    solar = vs.Actor(
        name="solar",
        signal=vs.StaticSignal(csolar),  # W
    )

    # (5) Battery / storage
    battery = vs.SimpleBattery(
        capacity=cbat_cap,      # Wh
        initial_soc=cbat_init,
        min_soc=cbat_soc,
    )

    # (2) Microgrid (created/registered with the environment)
    microgrid = env.add_microgrid(
        name="microgrid-1",
        actors=[load, solar],
        storage=battery,
        grid_signals={},   # keep empty for simplest case
    )
    time.sleep(30)

    # Run for 10 minutes
    env.run(until=cdur)

    # Optional: depending on Vessim version, you may have a way to inspect state here.
    # For example, some versions expose microgrid state via env or microgrid attributes.
    print("Simulation finished:", microgrid.name)


if __name__ == "__main__":
    main()
