#!/usr/bin/env python3
from __future__ import annotations
from typing import Optional, Tuple, Dict, Any

def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))

def soc_to_percent(soc_value: Optional[float]) -> Optional[float]:
    if soc_value is None:
        return None
    try:
        x = float(soc_value)
    except Exception:
        return None
    if 0.0 <= x <= 1.0:
        return x * 100.0
    return x

def capacity_scale_from_soc_percent(soc_percent: Optional[float]) -> float:
    if soc_percent is None:
        return 1.0
    if soc_percent <= 10.0:
        return 0.55
    if soc_percent <= 20.0:
        return 0.75
    if soc_percent <= 40.0:
        return 0.80
    if soc_percent <= 60.0:
        return 0.90
    if soc_percent <= 80.0:
        return 0.95
    return 1.00

def evaluate_queue_scale_from_carbon(
    request_time_iso: str,
    nearest_time_iso: Optional[str],
    carbon_raw: Optional[float],
) -> Tuple[float, Dict[str, Any]]:
    
    # Standard-Skalierung, falls keine Daten da sind
    scale = 1.0
    
    if carbon_raw is not None:
        if carbon_raw > 420:
            scale = 0.5  # Netz ist extrem schmutzig -> stark drosseln
        elif carbon_raw > 400:
            scale = 0.7  # Netz ist schmutzig -> halbe Kraft
        elif carbon_raw > 380:
            scale = 0.9  # Normal -> leichte Drosselung
        else:
            scale = 1.0  # Sehr grüner Strom -> Vollgas

    return scale, {
        "request_time": request_time_iso,
        "nearest_time": nearest_time_iso,
        "carbon_intensity": carbon_raw,
        "scale": scale,
    }

def evaluate_queue_scale_from_metrics(
    request_time_iso: str,
    nearest_time_iso: Optional[str],
    soc_raw: Optional[float],
    carbon_raw: Optional[float],
) -> Tuple[float, Dict[str, Any]]:
    
    # 1. SOC Basis-Skalierung (Eure alte Logik)
    soc_percent = soc_to_percent(soc_raw)
    base_scale = capacity_scale_from_soc_percent(soc_percent)

    # 2. Carbon-Aware Skalierung (Die neue Logik)
    # Typische WattTime Werte für CAISO-North: ~200 (Grün) bis ~450 (Dreckig)
    carbon_multiplier = 1.0
    
    if carbon_raw is not None:
        if carbon_raw > 420:
            carbon_multiplier = 0.5  # Netz ist extrem schmutzig -> stark drosseln
        elif carbon_raw > 400:
            carbon_multiplier = 0.7  # Netz ist schmutzig -> halbe Kraft
        elif carbon_raw > 380:
            carbon_multiplier = 0.9  # Normal -> leichte Drosselung
        else:
            carbon_multiplier = 1.0  # Sehr grüner Strom -> Vollgas

    # 3. Beide Metriken kombinieren
    final_scale = base_scale * carbon_multiplier
    final_scale = clamp(final_scale, 0.0, 1.0)

    return final_scale, {
        "request_time": request_time_iso,
        "nearest_time": nearest_time_iso,
        "soc_percent": soc_percent,
        "carbon_intensity": carbon_raw,
        "scale": final_scale,
    }

def evaluate_queue_scale_from_soc(
    request_time_iso: str,
    nearest_time_iso: Optional[str],
    soc_raw: Optional[float],
) -> Tuple[float, Dict[str, Any]]:
    soc_percent = soc_to_percent(soc_raw)
    scale = capacity_scale_from_soc_percent(soc_percent)
    scale = clamp(scale, 0.0, 1.0)

    return scale, {
        "request_time": request_time_iso,
        "nearest_time": nearest_time_iso,
        "soc_raw": soc_raw,
        "soc_percent": soc_percent,
        "scale": scale,
    }
