"""No-zero alphabet: maps symbols to digits in [1, b]."""

from __future__ import annotations

from typing import Iterable


class Alphabet:
    def __init__(self, symbols: Iterable[str]):
        syms = list(symbols)
        if not syms:
            raise ValueError("alphabet cannot be empty")
        if len(set(syms)) != len(syms):
            raise ValueError("alphabet symbols must be unique")
        self.symbols = syms
        self.b = len(syms)
        self._to_digit = {s: i + 1 for i, s in enumerate(syms)}
        self._to_symbol = {i + 1: s for i, s in enumerate(syms)}

    def to_digits(self, s: str) -> list[int]:
        return [self._to_digit[c] for c in s]

    def from_digits(self, digits: Iterable[int]) -> str:
        return "".join(self._to_symbol[d] for d in digits)

    @classmethod
    def lowercase(cls) -> "Alphabet":
        return cls([chr(ord("a") + i) for i in range(26)])
