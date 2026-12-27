from math import isfinite


def format_error_rate(rate):
    """Format an error ratio as a percentage wherever it is displayed."""
    if rate is None or not isfinite(rate):
        return "N/A"
    return f"{rate:.2%}"
