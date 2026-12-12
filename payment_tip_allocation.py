"""Deterministic integer-cent allocation for offline HORECA bill tips."""

class TipAllocationError(ValueError):
    pass


def allocate_tip(*, tip_cents: int, shares: dict[str, int]) -> dict[str, int]:
    """Allocate a tip proportionally to positive bill shares using largest remainder.

    Ties are resolved by stable share ID, making retries deterministic. This is
    an allocation helper only; it neither charges nor transfers money.
    """
    if isinstance(tip_cents, bool) or not isinstance(tip_cents, int) or tip_cents < 0:
        raise TipAllocationError("tip_cents must be a non-negative integer")
    if not isinstance(shares, dict) or not shares:
        raise TipAllocationError("at least one bill share is required")
    if any(not isinstance(k, str) or not k.strip() for k in shares):
        raise TipAllocationError("share IDs must be non-empty strings")
    if any(isinstance(value, bool) or not isinstance(value, int) or value <= 0
           for value in shares.values()):
        raise TipAllocationError("each share must be a positive integer-cent amount")
    total = sum(shares.values())
    floors = {key: (tip_cents * amount) // total for key, amount in shares.items()}
    remainders = {key: (tip_cents * amount) % total for key, amount in shares.items()}
    leftover = tip_cents - sum(floors.values())
    winners = sorted(shares, key=lambda key: (-remainders[key], key))[:leftover]
    for key in winners:
        floors[key] += 1
    return {key: floors[key] for key in sorted(floors)}
