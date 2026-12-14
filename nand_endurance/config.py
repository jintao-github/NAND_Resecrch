"""Typed experiment configuration.

``configs/experiment.json`` is merged over the dataclass defaults below: every
field has a documented default and unknown keys are ignored, so a partial
config file is always valid.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict

__all__ = [
    "DeviceSpec",
    "DisturbParams",
    "EnduranceParams",
    "ExperimentConfig",
    "RetentionParams",
    "WearLevelingParams",
]


@dataclass
class DeviceSpec:
    """Physical parameters of the device under test."""

    name: str = "generic-3d-tlc-512g"
    page_size_bytes: int = 16384
    pages_per_block: int = 768
    total_blocks: int = 43680
    codeword_bits: int = 8192
    ecc_correctable_bits: int = 40
    fresh_rber: float = 8.0e-4
    rated_pe_cycles: int = 1500

    @property
    def block_bytes(self) -> int:
        return self.page_size_bytes * self.pages_per_block

    @property
    def raw_capacity_gib(self) -> float:
        return self.total_blocks * self.block_bytes / float(2 ** 30)


@dataclass
class EnduranceParams:
    """Power-law RBER growth under P/E cycling."""

    wear_scale: float = 1200.0
    beta: float = 1.5
    saturation_rber: float = 0.04
    sigma: float = 0.04
    cycle_points: int = 12
    max_cycles: int = 5000
    seed: int = 2026


@dataclass
class RetentionParams:
    """Arrhenius acceleration for data-retention bake tests."""

    hours: float = 168.0
    temperature_c: float = 85.0
    reference_hours: float = 24.0
    reference_temperature_c: float = 25.0
    exponent: float = 0.33
    activation_ev: float = 1.1
    scale: float = 0.0005


@dataclass
class DisturbParams:
    """Read-disturb accumulation per read operation."""

    reads: int = 5_000_000
    reference_reads: int = 1_000_000
    rate: float = 0.1


@dataclass
class WearLevelingParams:
    """Block-allocation workload used by the wear-levelling simulator."""

    blocks: int = 256
    writes: int = 20000
    hot_fraction: float = 0.8
    hot_pool_fraction: float = 0.2
    seed: int = 7


@dataclass
class ExperimentConfig:
    """Top-level configuration object."""

    device: DeviceSpec = field(default_factory=DeviceSpec)
    endurance: EnduranceParams = field(default_factory=EnduranceParams)
    retention: RetentionParams = field(default_factory=RetentionParams)
    disturb: DisturbParams = field(default_factory=DisturbParams)
    wear_leveling: WearLevelingParams = field(default_factory=WearLevelingParams)
    output_dir: str = "data/processed"

    @classmethod
    def load(cls, path: str | Path) -> "ExperimentConfig":
        """Load a JSON config, falling back to defaults for missing keys."""
        raw: Dict[str, Any] = json.loads(Path(path).read_text(encoding="utf-8"))
        cfg = cls()
        for section in ("device", "endurance", "retention", "disturb", "wear_leveling"):
            target = getattr(cfg, section)
            for key, value in (raw.get(section) or {}).items():
                if hasattr(target, key):
                    setattr(target, key, value)
        if "output_dir" in raw:
            cfg.output_dir = raw["output_dir"]
        return cfg

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
