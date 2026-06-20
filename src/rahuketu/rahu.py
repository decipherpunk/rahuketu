"""Rahu: ascending signed bijective numeration. Zero-free integer state."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class RahuState:
    magnitude: int
    sigma: int
    length: int

    @classmethod
    def seed(cls, digit: int, sigma: int) -> "RahuState":
        if sigma not in (-1, +1):
            raise ValueError("sigma must be +1 or -1 (no zero)")
        if digit < 1:
            raise ValueError("digit must be >= 1 (no zero)")
        return cls(magnitude=digit, sigma=sigma, length=1)

    def step(self, digit: int, b: int) -> "RahuState":
        if not (1 <= digit <= b):
            raise ValueError(f"digit {digit} outside [1,{b}]")
        return RahuState(
            magnitude=self.magnitude * b + digit,
            sigma=self.sigma,
            length=self.length + 1,
        )

    @property
    def signed_value(self) -> int:
        return self.sigma * self.magnitude

    @property
    def tau(self) -> float:
        """Growth coordinate: log2 of magnitude. Finite, strictly positive."""
        return math.log2(self.magnitude)


def rahu_encode(digits: list[int], b: int, sigma: int = +1) -> int:
    if b < 1:
        raise ValueError("base must be >= 1")
    if not digits:
        raise ValueError("empty string has no bijective encoding")
    for d in digits:
        if not (1 <= d <= b):
            raise ValueError(f"digit {d} outside [1,{b}]")
    state = RahuState.seed(digits[0], sigma)
    for d in digits[1:]:
        state = state.step(d, b)
    return state.signed_value


def rahu_decode(n: int, b: int) -> tuple[list[int], int]:
    if b < 1:
        raise ValueError("base must be >= 1")
    if n == 0:
        raise ValueError("0 is not in the image of rahu_encode")
    sigma = 1 if n > 0 else -1
    x = abs(n)
    digits: list[int] = []
    while x > 0:
        x, r = divmod(x, b)
        if r == 0:  # bijective base-b: remainder 0 maps to digit b, borrow 1
            r = b
            x -= 1
        digits.append(r)
    digits.reverse()
    return digits, sigma
