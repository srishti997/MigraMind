"""Conservative output suppression, not proof against linkage attacks."""
def suppress_counts(counts: dict[str, int], *, minimum: int = 5) -> dict:
    if minimum < 2 or any(isinstance(n, bool) or not isinstance(n, int) or n < 0 for n in counts.values()):
        raise ValueError("invalid counts or threshold")
    if any(0 < n < minimum for n in counts.values()):
        return {name: None for name in counts}
    return dict(counts)

def approve_single_count_table(counts: dict[str, int], *, minimum: int = 5) -> dict:
    """Return a single table only if every nonzero count meets the threshold."""
    suppressed = suppress_counts(counts, minimum=minimum)
    if any(value is None for value in suppressed.values()):
        raise ValueError("small-cell disclosure risk")
    return suppressed