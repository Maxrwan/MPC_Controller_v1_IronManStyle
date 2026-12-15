from statistics import median

from experiments.a1_closure.preview_stress import Screen, budget, durations
from experiments.a1_closure.tracking_recovery import CASES


def test_prospective_stress():
    assert budget()[1] == 180
    assert vars(Screen(preview_s=0.2)) == vars(CASES["preview"])
    for name in ("irregular", "late", "early"):
        seq = durations(name) * 10
        slack = [
            (median(seq[max(i - 5, 0) : i]) if i else 0.15) + 0.04 - d
            for i, d in enumerate(seq[:60])
        ]
        assert [i + 1 for i, x in enumerate(slack) if x < 0] == ([28] if name == "late" else [])
        if name == "irregular":
            assert abs(min(slack) - 0.002) < 1e-10
