"""Round numbers before writing report files.

The rating fit is a numerical optimisation: run twice on the same data it can land a
tiny bit differently (in the 12th decimal). Rounded files only change when the
results really change, so the daily pipeline does not publish noise.
"""

import math

CSV_FLOAT = "%.4f"  # float_format for to_csv


def rounded(value, digits: int = 6):
    """Round every float inside dicts/lists (numpy numbers included)."""
    if isinstance(value, dict):
        return {k: rounded(v, digits) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [rounded(v, digits) for v in value]
    if isinstance(value, float) or type(value).__name__.startswith("float"):
        value = float(value)
        return value if math.isnan(value) else round(value, digits)
    return value
