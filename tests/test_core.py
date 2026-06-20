import math
from fractions import Fraction

import pytest

from rahuketu import (
    Alphabet,
    KetuState,
    RahuState,
    Step,
    cdf,
    ketu_decode,
    ketu_encode,
    rahu_decode,
    rahu_encode,
    roundtrip,
    trace,
)


def test_alphabet_lowercase_mapping_is_one_based_and_roundtrips():
    ab = Alphabet.lowercase()
    assert ab.b == 26
    assert ab.to_digits("az") == [1, 26]
    assert ab.from_digits([1, 26]) == "az"
    assert ab.from_digits(ab.to_digits("rahuketu")) == "rahuketu"


def test_alphabet_rejects_empty_and_duplicate_symbols():
    with pytest.raises(ValueError):
        Alphabet([])
    with pytest.raises(ValueError):
        Alphabet(["a", "a"])


def test_alphabet_rejects_unknown_symbol_or_digit():
    ab = Alphabet.lowercase()
    with pytest.raises(KeyError):
        ab.to_digits("A")
    with pytest.raises(KeyError):
        ab.from_digits([0])
    with pytest.raises(KeyError):
        ab.from_digits([27])


def test_rahu_state_seed_step_tau_and_signed_value():
    state = RahuState.seed(2, -1)
    assert state.magnitude == 2
    assert state.sigma == -1
    assert state.length == 1
    assert state.signed_value == -2
    assert state.tau == math.log2(2)
    state = state.step(3, 10)
    assert state.magnitude == 23
    assert state.sigma == -1
    assert state.length == 2
    assert state.signed_value == -23


def test_rahu_state_rejects_zero_and_invalid_sigma():
    with pytest.raises(ValueError):
        RahuState.seed(0, 1)
    with pytest.raises(ValueError):
        RahuState.seed(1, 0)
    with pytest.raises(ValueError):
        RahuState.seed(1, 2)
    with pytest.raises(ValueError):
        RahuState.seed(1, 1).step(0, 10)
    with pytest.raises(ValueError):
        RahuState.seed(1, 1).step(11, 10)


def test_rahu_encode_decode_roundtrip_positive_negative_and_boundary_digits():
    for digits in ([1], [26], [1, 26], [26, 26], [18, 1, 8, 21]):
        n = rahu_encode(list(digits), 26)
        back, sigma = rahu_decode(n, 26)
        assert back == list(digits)
        assert sigma == 1
        n = rahu_encode(list(digits), 26, sigma=-1)
        back, sigma = rahu_decode(n, 26)
        assert back == list(digits)
        assert sigma == -1


def test_rahu_encode_decode_rejects_invalid_values():
    with pytest.raises(ValueError):
        rahu_encode([], 26)
    with pytest.raises(ValueError):
        rahu_decode(0, 26)
    with pytest.raises(ValueError):
        rahu_encode([0], 26)
    with pytest.raises(ValueError):
        rahu_encode([27], 26)
    with pytest.raises(ValueError):
        rahu_encode([1], 26, sigma=0)
    with pytest.raises(ValueError):
        rahu_decode(1, 0)


def test_cdf_builds_exact_distribution_and_rejects_invalid_probabilities():
    probs = [Fraction(1, 4)] * 4
    assert cdf(probs) == [Fraction(0), Fraction(1, 4), Fraction(1, 2), Fraction(3, 4), Fraction(1)]
    with pytest.raises(ValueError):
        cdf([Fraction(0), Fraction(1)])
    with pytest.raises(ValueError):
        cdf([Fraction(1, 3), Fraction(1, 3)])


def test_ketu_initial_state_and_step_interval_properties():
    table = cdf([Fraction(1, 2), Fraction(1, 2)])
    state = KetuState.initial()
    assert state.midpoint == Fraction(1, 2)
    assert state.scale == Fraction(1)
    assert state.low == Fraction(0)
    assert state.high == Fraction(1)
    assert state.width == Fraction(1)
    state = state.step(2, table)
    assert state.low == Fraction(1, 2)
    assert state.high == Fraction(1)
    assert state.midpoint == Fraction(3, 4)
    assert state.scale == Fraction(1, 2)
    assert state.width == Fraction(1, 2)
    assert state.upsilon == 1.0
    with pytest.raises(ValueError):
        state.step(0, table)
    with pytest.raises(ValueError):
        state.step(3, table)


def test_ketu_encode_decode_uniform_and_skewed_roundtrip():
    uniform = [Fraction(1, 4)] * 4
    assert ketu_decode(ketu_encode([1, 4, 2], uniform).midpoint, 3, uniform) == [1, 4, 2]
    skewed = [Fraction(1, 2), Fraction(1, 4), Fraction(1, 8), Fraction(1, 8)]
    encoded = ketu_encode([1, 2, 4, 3], skewed)
    assert ketu_decode(encoded.midpoint, 4, skewed) == [1, 2, 4, 3]
    assert encoded.low < encoded.midpoint < encoded.high


def test_ketu_sigma_minus_processes_reverse_stream_but_decodes_original_order():
    probs = [Fraction(1, 4)] * 4
    digits = [1, 2, 3, 4]
    fwd = ketu_encode(digits, probs, sigma=1)
    rev = ketu_encode(digits, probs, sigma=-1)
    assert fwd.midpoint != rev.midpoint
    assert ketu_decode(rev.midpoint, len(digits), probs, sigma=-1) == digits


def test_ketu_rejects_invalid_sigma_digit_and_outside_point():
    probs = [Fraction(1, 2), Fraction(1, 2)]
    with pytest.raises(ValueError):
        ketu_encode([1], probs, sigma=0)
    with pytest.raises(ValueError):
        ketu_decode(Fraction(1, 2), 1, probs, sigma=0)
    with pytest.raises(ValueError):
        ketu_encode([3], probs)
    with pytest.raises(ValueError):
        ketu_decode(Fraction(2), 1, probs)


def test_trace_reports_one_step_per_symbol_and_roundtrip_agrees():
    ab = Alphabet.lowercase()
    steps = trace("hello", ab)
    assert len(steps) == 5
    assert isinstance(steps[0], Step)
    assert [s.k for s in steps] == [1, 2, 3, 4, 5]
    assert [s.symbol for s in steps] == list("hello")
    assert [s.digit for s in steps] == ab.to_digits("hello")
    assert steps[-1].ketu_low < steps[-1].ketu_midpoint < steps[-1].ketu_high
    assert steps[-1].ketu_width == steps[-1].ketu_scale
    assert steps[-1].redundancy == pytest.approx(steps[-1].tau - steps[-1].upsilon)
    assert roundtrip("hello", ab)["agrees"]


def test_trace_supports_nonuniform_information_coordinate():
    ab = Alphabet(["a", "b"])
    probs = [Fraction(3, 4), Fraction(1, 4)]
    steps = trace("ab", ab, probs=probs)
    assert steps[0].a == pytest.approx(-math.log2(3 / 4) / math.log2(2))
    assert steps[1].a == pytest.approx(2.0)


def test_trace_and_roundtrip_respect_sigma_choices():
    ab = Alphabet.lowercase()
    rt = roundtrip("abc", ab, sigma_rahu=-1, sigma_ketu=-1)
    assert rt["agrees"]
    assert rt["rahu_integer"] < 0
    assert rt["rahu_sigma_recovered"] == -1
    steps = trace("abc", ab, sigma_rahu=-1, sigma_ketu=-1)
    assert all(s.rahu_value < 0 for s in steps)


def test_trace_rejects_invalid_inputs():
    ab = Alphabet.lowercase()
    with pytest.raises(ValueError):
        trace("", ab)
    with pytest.raises(ValueError):
        trace("a", ab, sigma_rahu=0)
    with pytest.raises(ValueError):
        trace("a", ab, sigma_ketu=0)
    with pytest.raises(ValueError):
        trace("a", ab, probs=[Fraction(1)])
