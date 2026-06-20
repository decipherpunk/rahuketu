"""Ketu: descending arithmetic coding as (midpoint, scale). Zero-free interval."""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class KetuState:
    midpoint: Fraction
    scale: Fraction

    @classmethod
    def initial(cls) -> "KetuState":
        return cls(midpoint=Fraction(1, 2), scale=Fraction(1))

    def step(self, digit: int, table: list[Fraction]) -> "KetuState":
        if not (1 <= digit < len(table)):
            raise ValueError(f"digit {digit} outside [1,{len(table) - 1}]")
        w = self.scale
        low = self.midpoint - w / 2
        new_low = low + w * table[digit - 1]
        new_scale = w * (table[digit] - table[digit - 1])
        new_midpoint = new_low + new_scale / 2
        return KetuState(midpoint=new_midpoint, scale=new_scale)

    @property
    def low(self) -> Fraction:
        return self.midpoint - self.scale / 2

    @property
    def high(self) -> Fraction:
        return self.midpoint + self.scale / 2

    @property
    def width(self) -> Fraction:
        return self.scale

    @property
    def upsilon(self) -> float:
        """Shrink-as-growth coordinate: -log2 of scale. Finite, positive after step 1.

        Computed as log2(den) - log2(num) on the exact Fraction. math.log2 accepts
        big ints, so this stays valid for long sequences where float(scale) would
        underflow to 0.0 (and -log2(0.0) is undefined)."""
        return math.log2(self.scale.denominator) - math.log2(self.scale.numerator)


def cdf(probs: list[Fraction]) -> list[Fraction]:
    out = [Fraction(0)] * (len(probs) + 1)
    for i, p in enumerate(probs):
        if p <= 0:
            raise ValueError("probabilities must be strictly positive (no zero)")
        out[i + 1] = out[i] + p
    if out[-1] != 1:
        raise ValueError(f"probabilities must sum to 1, got {out[-1]}")
    return out


def ketu_encode(digits: list[int], probs: list[Fraction], sigma: int = +1) -> KetuState:
    """Encode digits into a Ketu interval. sigma=-1 processes right-to-left."""
    if sigma not in (-1, +1):
        raise ValueError("sigma must be +1 or -1 (no zero)")
    table = cdf(probs)
    b = len(probs)
    stream = digits if sigma == +1 else list(reversed(digits))
    state = KetuState.initial()
    for d in stream:
        if not (1 <= d <= b):
            raise ValueError(f"digit {d} outside [1,{b}]")
        state = state.step(d, table)
    return state


def ketu_decode(point: Fraction, length: int, probs: list[Fraction], sigma: int = +1) -> list[int]:
    """Recover digits in original order from a point inside the interval."""
    if sigma not in (-1, +1):
        raise ValueError("sigma must be +1 or -1 (no zero)")
    table = cdf(probs)
    b = len(probs)
    state = KetuState.initial()
    decoded: list[int] = []
    for _ in range(length):
        w = state.scale
        low = state.low
        for d in range(1, b + 1):
            lo_d = low + w * table[d - 1]
            hi_d = low + w * table[d]
            if lo_d <= point < hi_d:
                decoded.append(d)
                state = state.step(d, table)
                break
        else:
            raise ValueError(f"point {point} outside the current interval")
    return decoded if sigma == +1 else list(reversed(decoded))
