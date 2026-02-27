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
