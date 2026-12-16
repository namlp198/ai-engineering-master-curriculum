import pytest
from llm_client import Completion, LLMError
from position import build_haystack, run_position_experiment

NEEDLE = "Ngưỡng điện áp ngắt của kênh K7 là 17.35 V."


@pytest.mark.parametrize("position", [0.0, 0.05, 0.5, 0.95, 1.0])
def test_needle_lands_at_position(position):
    lines = build_haystack(NEEDLE, position, n_chars=20_000).splitlines()
    assert lines.count(NEEDLE) == 1
    assert lines.index(NEEDLE) / (len(lines) - 1) == pytest.approx(position, abs=0.01)


def test_haystack_is_deterministic_and_sized():
    a = build_haystack(NEEDLE, 0.5, 20_000, seed=3)
    assert a == build_haystack(NEEDLE, 0.5, 20_000, seed=3)
    assert a != build_haystack(NEEDLE, 0.5, 20_000, seed=4)
    assert 20_000 <= len(a) < 20_300


def test_invalid_position():
    with pytest.raises(ValueError):
        build_haystack(NEEDLE, 1.5, 100)


class ForgetfulClient:
    """Chỉ trả lời đúng khi kim nằm ở nửa đầu."""

    def complete(self, messages, max_tokens=0):
        lines = messages[0]["content"].splitlines()
        early = lines.index(NEEDLE) < len(lines) / 2
        return Completion("17.35 V" if early else "không rõ", "f", "stop", 900, 5, 0.1, 0.1, 0.2)


def test_experiment_measures_rate_per_position():
    r = run_position_experiment(
        ForgetfulClient(), NEEDLE, "Ngưỡng ngắt K7?", ["17.35"], n_chars=5_000, trials=3
    )
    assert r[0.05]["rate"] == 1.0
    assert r[0.95]["rate"] == 0.0
    assert r[0.05]["max_input_tokens"] == 900


def test_experiment_counts_errors_separately():
    class Broken:
        def complete(self, messages, max_tokens=0):
            raise LLMError("x")

    r = run_position_experiment(Broken(), NEEDLE, "?", ["a"], 1_000, positions=(0.5,), trials=2)
    assert r[0.5] == {"rate": None, "answered": 0, "errors": 2, "max_input_tokens": None}
