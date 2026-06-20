"""RahuKetu: a zero-free encoding framework.

Signed bijective numeration (Rahu, ascending) and arithmetic coding
(Ketu, descending), unified by a (tau, upsilon, a) log-space trajectory.
"""

from .alphabet import Alphabet
from .ketu import KetuState, cdf, ketu_decode, ketu_encode
from .rahu import RahuState, rahu_decode, rahu_encode
from .trace import Step, roundtrip, trace

__version__ = "0.1.0"

__all__ = [
    "Alphabet",
    "RahuState",
    "rahu_encode",
    "rahu_decode",
    "KetuState",
    "ketu_encode",
    "ketu_decode",
    "cdf",
    "Step",
    "trace",
    "roundtrip",
]
