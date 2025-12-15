import argparse
import signal
import sys
import yaml
from pathlib import Path
from typing import Dict, Any

import vessim as vs




# Somit wird das script nicht abrupt beendet wenn k8s pod aufhoert zu laufen
shutdown_requested = False
def handle_sigterm(signum, frame):
    """
    Signal-Handler für SIGTERM und SIGINT.
    Setzt ein Flag, damit das Programm kontrolliert beendet werden kann.
    """
    global shutdown_requested
    shutdown_requested = True
    print("SIGTERM empfangen: sauberes Beenden angefordert", flush=True)


signal.signal(signal.SIGTERM, handle_sigterm)
signal.signal(signal.SIGINT, handle_sigterm)


def load_config(config_path: Path) -> Dict[str, Any]:
    """
    input ist der pfad zur yaml
    return ist yaml als dictionary
    """
    with config_path.open("r") as f:
        return yaml.safe_load(f)


def build_actor(actor) :
    """
    input ist dictionary welches die paramter fuer einen actor enthalten
    return vs.actor objekt
    """
    actor_type = actor["type"]

    if actor_type == "static":
        signal_obj = vs.StaticSignal(value=actor["value"])

    elif actor_type == "trace":
        signal_obj = vs.Trace.load(
            actor["trace"],
            column=actor["column"],
            params={"scale": actor.get("scale", 1)},
        )

    else:
        print("neuer signal type")

    return vs.Actor(name=actor["name"], signal=signal_obj)


def build_storage(storage):
    """
    input ist dictionary welches die paramter fuer den storage enthalten
    return vs.simplebattery objekt

    fehlen noch  ein paar Attribute fuer simple battery
    """
    storage_type = storage["type"]

    if storage_type == "simple_battery":
        return vs.SimpleBattery(capacity=storage["capacity"])

    print("neuer storage typ")

def build_environment(config , output_dir ):
    """
    input ist dictioanry welches die config enthaelt und ein output pfad
    output ist ein vs.environment objekt
    """
    sim = config["simulation"]

    env = vs.Environment(
        sim_start=sim["start"],
        step_size=sim["step_size_seconds"],
    )

    for grid in config.get("microgrids", []):
        actors = [build_actor(a) for a in grid.get("actors", [])]

        storage = None
        if "storage" in grid:
            storage = build_storage(grid["storage"])

        microgrid = env.add_microgrid(
            name=grid["name"],
            actors=actors,
            storage=storage,
        )

        # Monitor für Simulationsergebnisse anhängen
        result_file = output_dir / config["output"]["results_file"]
        monitor = vs.Monitor([microgrid], outfile=str(result_file))
        env.add_controller(monitor)

    return env


# ---------- Hauptprogramm ----------

def main():
    parser = argparse.ArgumentParser(description="Vessim Kubernetes Runner")
    parser.add_argument("--config", required=True)   # Pfad zur config file
    parser.add_argument("--output", required=True)   # Pfad zum output

    args = parser.parse_args()

    config_path = Path(args.config)
    output_dir = Path(args.output)

    output_dir.mkdir(parents=True, exist_ok=True)

    print("Lade Konfiguration")
    config = load_config(config_path)

    print("Erstelle Vessim-Umgebung")
    env = build_environment(config, output_dir)

    duration = config["simulation"]["duration_seconds"]

    print("Starten der Simulation für Sekunden")

    env.run(until=duration)



if __name__ == "__main__":
    main()

