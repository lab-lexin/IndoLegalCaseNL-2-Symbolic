"""Deterministic category allocation and random sampling without replacement."""

from __future__ import annotations

import hashlib
import random
from fractions import Fraction
from typing import TypeVar

T = TypeVar("T")


def shuffled(values: list[T], seed: int, purpose: str) -> list[T]:
    """Use a stable named random stream, independent of Python's randomized hash()."""
    digest = hashlib.sha256(f"{seed}:{purpose}".encode("utf-8")).digest()
    result = list(values)
    random.Random(int.from_bytes(digest, "big")).shuffle(result)
    return result


def allocate(total: int, weights: dict[str, int | Fraction]) -> dict[str, int]:
    """Hamilton allocation: floor ideal counts, then assign the largest remainders."""
    if total < 0 or any(value < 0 for value in weights.values()):
        raise ValueError("Allocation counts and weights cannot be negative.")
    denominator = sum(weights.values())
    if denominator <= 0:
        if total:
            raise ValueError("A positive allocation needs positive reference weights.")
        return dict.fromkeys(weights, 0)
    ideals = {key: Fraction(total * weight, denominator) for key, weight in weights.items()}
    counts = {key: int(value) for key, value in ideals.items()}
    remaining = total - sum(counts.values())
    order = sorted(weights, key=lambda key: (-(ideals[key] - counts[key]), key))
    for key in order[:remaining]:
        counts[key] += 1
    return counts


def available_allocation(
    requested: int, weights: dict[str, int], available: dict[str, int], shrink: bool,
) -> tuple[int, dict[str, int]]:
    """Preserve reference shares; shrinking never fills a missing class with another."""
    quotas = allocate(requested, weights)
    missing = {
        key: {"required": count, "available": available.get(key, 0)}
        for key, count in quotas.items() if count > available.get(key, 0)
    }
    if not missing:
        return requested, quotas
    if not shrink:
        raise ValueError(f"Reference proportions cannot be supplied: {missing}")
    denominator = sum(weights.values())
    # Any feasible Hamilton quota has floor(N * weight / denominator) <= capacity.
    upper = min(requested, sum(available.get(key, 0) for key in weights))
    for key, weight in weights.items():
        if weight:
            upper = min(upper, ((available.get(key, 0) + 1) * denominator - 1) // weight)
    # Largest-remainder counts are not always monotone, so do not binary-search N.
    for size in range(upper, -1, -1):
        quotas = allocate(size, weights)
        if all(count <= available.get(key, 0) for key, count in quotas.items()):
            return size, quotas
    raise ValueError("No feasible reference allocation found.")


def bounded_allocation(total: int, weights: dict[str, int], capacity: dict[str, int]) -> dict[str, int]:
    """Round split quotas to an exact total, respecting remaining cases per category."""
    if total > sum(capacity.values()):
        raise ValueError("Split allocation exceeds remaining case capacity.")
    denominator = sum(weights.values())
    if denominator == 0:
        return allocate(total, weights)
    counts = {
        key: min(total * weight // denominator, capacity.get(key, 0))
        for key, weight in weights.items()
    }
    while sum(counts.values()) < total:
        choices = [key for key in weights if counts[key] < capacity.get(key, 0)]
        key = min(choices, key=lambda item: (-(total * weights[item] - counts[item] * denominator), item))
        counts[key] += 1
    return counts


def stratified_order(pools: dict[str, list[T]], seed: int, purpose: str) -> list[T]:
    """Interleave seeded category lists for nested, approximately proportional prefixes."""
    total = sum(map(len, pools.values()))
    labels = shuffled(sorted(pools), seed, purpose + ":ties")
    priority = {label: index for index, label in enumerate(labels)}
    used = dict.fromkeys(pools, 0)
    rows = {key: shuffled(values, seed, purpose + ":" + key) for key, values in pools.items()}
    result = []
    for position in range(1, total + 1):
        choices = [key for key in pools if used[key] < len(pools[key])]
        key = min(choices, key=lambda item: (
            -(position * len(pools[item]) - used[item] * total), priority[item],
        ))
        result.append(rows[key][used[key]])
        used[key] += 1
    return result
