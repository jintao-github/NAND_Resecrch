"""Generate the synthetic sample measurement file shipped in ``data/raw/``.

The values come from the same power-law model with multiplicative noise, so
``python -m nand_endurance fit`` on the sample recovers roughly the defaults.
"""

from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nand_endurance import dataset  # noqa: E402
from nand_endurance.config import DeviceSpec, EnduranceParams  # noqa: E402
from nand_endurance.models import endurance  # noqa: E402

DIES = ("D0", "D1", "D2")
BLOCK = 512
CYCLE_NODES = (0, 100, 300, 500, 1000, 1500, 2000, 3000, 4000, 5000)
CODEWORDS_PER_BLOCK = 512


def main() -> int:
    device = DeviceSpec()
    params = EnduranceParams()
    bits = CODEWORDS_PER_BLOCK * device.codeword_bits
    rng = random.Random(11)

    rows = []
    for die in DIES:
        for cycles in CYCLE_NODES:
            expected = endurance.cycle_rber(cycles, device, params)
            noisy = expected * math.exp(0.05 * rng.gauss(0.0, 1.0))
            rows.append(
                {
                    "die": die,
                    "block": BLOCK,
                    "cycles": cycles,
                    "bits": bits,
                    "errors": int(round(noisy * bits)),
                }
            )

    target = Path(__file__).resolve().parents[1] / "data" / "raw" / "pe_cycle_sample.csv"
    dataset.write_csv(target, rows, ["die", "block", "cycles", "bits", "errors"])
    print(f"wrote {len(rows)} rows to {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

