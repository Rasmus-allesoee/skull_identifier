import numpy as np

from skullbench import confirm, tell
from skullid.evidence import OTHER

FOX, DOG = "Vulpes vulpes", "Canis familiaris"
MODEL = dict(
    centre=np.zeros(3), matrix=np.eye(3), names=np.array([FOX, DOG, "Capra hircus"]),
    directions=np.eye(3), offsets=np.zeros(3), sides=np.array(["side"] * 3), blend=16.0,
)  # fmt: skip
HOW = dict(sharpness=16, agreement=0.5, margin=0.0, threshold=-9.0, refusal="similarity")


def held(key, label, view):
    return dict(at=f"x/{key}.jpg", skull=key[:-1], view=view, quality="clear", label=label)


def test_every_arm_names_photographs_and_pairs():
    rows = [
        held("1b", FOX, "below"),
        held("1s", FOX, "side"),
        held("2s", "Capra hircus", "side"),
    ]
    seen = {"x/1b.jpg": [1, 0.9, 0], "x/1s.jpg": [0.5, 0.6, 0], "x/2s.jpg": [0, 0, 1]}
    seen = {k: np.array(v, float) for k, v in seen.items()}
    how = HOW | dict(outside=["Capra hircus"])
    one, joint = confirm.answers(
        dict(new=(MODEL, how, seen), old=(MODEL, how, seen)), dict(test=rows)
    )
    assert len(one) == 6 and len(joint) == 2
    assert [r["hit"] for r in one[:3]] == [1, 0, 0]
    assert (
        one[2]["named"] == 0 and one[2]["listed"] == 0
    )  # a goat is refused, not called a sheep
    assert joint[0]["skull"] == "1" and joint[0]["views"] == "below + side"
    assert all(r["taught"] for r in one) and OTHER not in {r["guess"] for r in one}


def test_a_changed_or_unknown_freeze_does_not_count(tmp_path):
    assert not confirm.committed(tmp_path / "frozen.json")


def test_wilson_stays_inside():
    low, high = confirm.wilson(0, 10)
    assert low < 1e-9 and 0.2 < high < 0.35


def test_strangers_are_counted_apart(capsys):
    row = dict(
        part="p", arm="a", listed="0", taught="1", named="0", truth="Capra hircus", guess=FOX
    )
    out = tell.strangers([row, row | dict(taught="0", named="1")], [], "a")
    assert out[0]["known_refused"] == 1 and out[0]["never_met_refused"] == 0
    assert "Capra hircus as Vulpes vulpes 1" in capsys.readouterr().out
