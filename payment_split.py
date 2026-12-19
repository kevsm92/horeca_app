"""Offline deterministic integer-cent bill splitting; no charges or transfers."""

class SplitBillError(ValueError):
    pass


def allocate_bill(*, total_cents: int, shares: dict[str, int]) -> dict[str, int]:
    """Allocate a bill proportionally by positive integer-cent share weights.

    Largest-remainder rounding conserves every cent; ties use stable share IDs.
    Weights represent agreed portions, not payment attempts or captured funds.
    """
    if type(total_cents) is not int or total_cents < 0:
        raise SplitBillError("total_cents must be a non-negative integer")
    if not isinstance(shares, dict) or not shares:
        raise SplitBillError("at least one share is required")
    if any(type(key) is not str or not key.strip() for key in shares):
        raise SplitBillError("share IDs must be non-empty strings")
    if any(type(weight) is not int or weight <= 0 for weight in shares.values()):
        raise SplitBillError("share weights must be positive integers")
    denominator = sum(shares.values())
    allocations = {key: (total_cents * weight) // denominator for key, weight in shares.items()}
    remainders = {key: (total_cents * weight) % denominator for key, weight in shares.items()}
    remaining = total_cents - sum(allocations.values())
    for key in sorted(shares, key=lambda item: (-remainders[item], item))[:remaining]:
        allocations[key] += 1
    return {key: allocations[key] for key in sorted(allocations)}
