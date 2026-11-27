"""Load project settings and public targets from config/*.yaml."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = ROOT / "config"


@dataclass(frozen=True)
class Paths:
    data_dir: Path
    output_dir: Path

    @property
    def raw(self) -> Path:
        return self.data_dir / "raw"

    @property
    def interim(self) -> Path:
        return self.data_dir / "interim"

    def ensure(self) -> "Paths":
        for p in (self.raw, self.interim, self.output_dir):
            p.mkdir(parents=True, exist_ok=True)
        return self


def real_paths() -> Paths:
    return Paths(ROOT / "data", ROOT / "outputs").ensure()


def synthetic_paths() -> Paths:
    """Synthetic test data lives in its own folders so it can never be
    mistaken for, or mixed into, the real outputs."""
    return Paths(ROOT / "data_synthetic", ROOT / "outputs_synthetic").ensure()


def load_settings() -> dict:
    with open(CONFIG_DIR / "settings.yaml") as f:
        return yaml.safe_load(f)


def load_targets() -> dict:
    with open(CONFIG_DIR / "targets.yaml") as f:
        return yaml.safe_load(f)


def cpi_index(settings: dict, years) -> dict[int, float]:
    """CPI-U by year, extended forward/backward at the configured rate."""
    cpi = {int(k): float(v) for k, v in settings["cpi_u"].items()}
    rate = float(settings.get("cpi_extension_rate", 0.025))
    lo, hi = min(cpi), max(cpi)
    out = {}
    for y in years:
        y = int(y)
        if y in cpi:
            out[y] = cpi[y]
        elif y > hi:
            out[y] = cpi[hi] * (1 + rate) ** (y - hi)
        else:
            out[y] = cpi[lo] / (1 + rate) ** (lo - y)
    return out
