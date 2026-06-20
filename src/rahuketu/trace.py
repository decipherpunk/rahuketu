"""Compound map: the (tau, upsilon, a) log-space trajectory and roundtrip."""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction

from .alphabet import Alphabet
from .ketu import KetuState, cdf, ketu_decode, ketu_encode
from .rahu import RahuState, rahu_decode, rahu_encode


@dataclass
class Step:
    k: int
    symbol: str
    digit: int
    rahu_value: int
    tau: float
    upsilon: float
    a: float
    ketu_midpoint: Fraction
    ketu_scale: Fraction

    @property
    def ketu_low(self) -> Fraction:
        return self.ketu_midpoint - self.ketu_scale / 2

    @property
    def ketu_high(self) -> Fraction:
        return self.ketu_midpoint + self.ketu_scale / 2

    @property
    def ketu_width(self) -> Fraction:
        return self.ketu_scale

    @property
    def redundancy(self) -> float:
        """tau - upsilon: cumulative redundancy of bijective vs arithmetic coding."""
        return self.tau - self.upsilon


def trace(
    s: str,
    alphabet: Alphabet,
    probs: list[Fraction] | None = None,
    sigma_rahu: int = +1,
    sigma_ketu: int = +1,
) -> list[Step]:
    """Per-step (tau, upsilon, a) trajectory.

    Rahu always advances in forward string order, so each Step's symbol/digit/
    rahu_value/tau are forward-indexed. With sigma_ketu=-1 the Ketu stream is
    processed in reverse, so that step's a (info term) and upsilon refer to the
    reverse-order position, NOT the same original index as the Rahu fields. With
    the default sigma_ketu=+1 the two align.
    """
    if sigma_rahu not in (-1, +1) or sigma_ketu not in (-1, +1):
        raise ValueError("sigmas must be +1 or -1 (no zero)")
    if not s:
        raise ValueError("empty string has no trajectory")
    digits = alphabet.to_digits(s)
    b = alphabet.b
    if probs is None:
        probs = [Fraction(1, b)] * b
    if len(probs) != b:
        raise ValueError("probs length must match alphabet size")
    table = cdf(probs)

    ketu_stream = digits if sigma_ketu == +1 else list(reversed(digits))
    rahu = RahuState.seed(digits[0], sigma_rahu)
    ketu = KetuState.initial().step(ketu_stream[0], table)
    log2_b = math.log2(b)

    def info(digit: int) -> float:
        return -math.log2(float(probs[digit - 1])) / log2_b

    def snapshot(k: int, sym: str, d_rahu: int, d_ketu: int) -> Step:
        return Step(
            k=k,
            symbol=sym,
            digit=d_rahu,
            rahu_value=rahu.signed_value,
            tau=rahu.tau,
            upsilon=ketu.upsilon,
            a=info(d_ketu),
            ketu_midpoint=ketu.midpoint,
            ketu_scale=ketu.scale,
        )

    steps = [snapshot(1, s[0], digits[0], ketu_stream[0])]
    for k, ((sym, d_rahu), d_ketu) in enumerate(
        zip(zip(s[1:], digits[1:]), ketu_stream[1:]), start=2
    ):
        rahu = rahu.step(d_rahu, b)
        ketu = ketu.step(d_ketu, table)
        steps.append(snapshot(k, sym, d_rahu, d_ketu))
    return steps


def roundtrip(
    s: str,
    alphabet: Alphabet,
    probs: list[Fraction] | None = None,
    sigma_rahu: int = +1,
    sigma_ketu: int = +1,
) -> dict:
    digits = alphabet.to_digits(s)
    b = alphabet.b

    n = rahu_encode(digits, b, sigma=sigma_rahu)
    rahu_digits, sigma_back = rahu_decode(n, b)
    rahu_s = alphabet.from_digits(rahu_digits)

    if probs is None:
        probs = [Fraction(1, b)] * b
    ketu_state = ketu_encode(digits, probs, sigma=sigma_ketu)
    ketu_digits = ketu_decode(ketu_state.midpoint, len(digits), probs, sigma=sigma_ketu)
    ketu_s = alphabet.from_digits(ketu_digits)

    return {
        "input": s,
        "rahu_integer": n,
        "rahu_decoded": rahu_s,
        "rahu_sigma_recovered": sigma_back,
        "ketu_interval": (ketu_state.low, ketu_state.high),
        "ketu_width": ketu_state.width,
        "ketu_midpoint": ketu_state.midpoint,
        "ketu_decoded": ketu_s,
        "tau_final": math.log2(abs(n)),
        "upsilon_final": (math.log2(ketu_state.scale.denominator)
                          - math.log2(ketu_state.scale.numerator)),
        "agrees": rahu_s == s and ketu_s == s and sigma_back == sigma_rahu,
    }
