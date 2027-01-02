"""Places, careful answers and broken skulls, on made-up numbers."""

import json
import math

import numpy as np
import pytest

from skullbench import sets
from skullbench.common import digest

FOX, COYOTE, STOAT, MINK = "Vulpes vulpes", "Canis latrans", "Mustela erminea", "Neogale vison"
NAMES = [COYOTE, STOAT, MINK, FOX]


@pytest.fixture
def table(tmp_path):
    """A world of four species in which coyotes live in the west and foxes everywhere."""
    from skullid.place import packed

    west, east = [5.0, 0.2, 1.0, 3.0], [0.0, 1.0, 1.0, 5.0]
    index = np.full((4, 8), -1, np.int32)
    index[:2, :4], index[:2, 4:] = 0, 1
    path = tmp_path / "places.npz"
    np.savez(
        path, settings=json.dumps(dict(power=0.5, floor=0.03)), names=np.array(NAMES), rows=packed([west, east]), index=index,
        areas=packed([east, west]), area_titles=np.array(["Denmark", "Texas, United States"]), area_names=np.array(["denmark", "dk", "texas"]), area_rows=np.array([0, 0, 1]),
        town_names=np.array(["paris", "paris"]), town_in=np.array(["France", "Texas, United States"]), town_lat=np.array([48.8, 33.6]), town_lon=np.array([2.3, -95.5]),
    )  # fmt: skip
    return path


def test_shares_survive_being_packed_in_a_byte():
    from skullid.place import opened, packed

    x = np.array([[0.0, 1.0, 10.0, 100.0]])
    assert opened(packed(x))[0] == pytest.approx([0, 0.01, 0.1, 1], abs=0.003)


def test_a_place_is_a_country_a_town_or_coordinates(table):
    from skullid.place import Places

    places = Places(table)
    denmark, texas = places.find("DK"), places.find("Texas")
    assert denmark.text == "Denmark" and denmark.likely[FOX] == 1
    assert denmark.likely[COYOTE] == pytest.approx(0.03) and texas.likely[COYOTE] == 1
    assert places.find("Paris").text == "Paris, France"
    assert places.find("paris, texas").likely[COYOTE] == 1
    assert places.find("50, 10").likely[COYOTE] < 0.1
    assert places.find("-80, 10") is None
    with pytest.raises(ValueError, match="Denmark"):
        places.find("Danmrk")
    with pytest.raises(ValueError, match="latitude"):
        places.find("156.15, 10.2")


def test_a_phone_photograph_tells_its_place(tmp_path):
    from PIL import Image
    from PIL.TiffImagePlugin import IFDRational

    from skullid.place import of_photograph

    im, exif = Image.new("RGB", (8, 8)), Image.Exif()
    im.save(tmp_path / "bare.jpg")
    assert of_photograph(tmp_path / "bare.jpg") is None
    gps = exif.get_ifd(0x8825)
    gps |= {1: "N", 2: (IFDRational(56), IFDRational(9), IFDRational(0)), 3: "W", 4: (IFDRational(10), IFDRational(30), IFDRational(0))}  # fmt: skip
    exif[0x8825] = gps
    im.save(tmp_path / "phone.jpg", exif=exif)
    assert of_photograph(tmp_path / "phone.jpg") == pytest.approx((56.15, -10.5))


def test_the_answer_stops_at_the_rank_it_is_sure_of():
    from skullid.evidence import level

    family = {FOX: "dogs", COYOTE: "dogs", STOAT: "mustelids", "Mustela nivalis": "mustelids", MINK: "mustelids"}.get  # fmt: skip
    limits = (0.6, 0.9, 0.58)
    assert level([(FOX, 0.7), (COYOTE, 0.3)], limits, family) == ("species", FOX, 0.7)
    two = [(STOAT, 0.5), ("Mustela nivalis", 0.45), (MINK, 0.05)]
    assert level(two, limits, family)[:2] == ("genus", "Mustela")
    assert level([(FOX, 0.4), (COYOTE, 0.4), (MINK, 0.2)], limits, family)[:2] == (
        "family",
        "dogs",
    )
    assert level([(FOX, 0.5), (MINK, 0.5)], limits, family) == ("unsure", None, 0.0)


def test_a_broken_skull_may_be_shorter_but_not_longer():
    from skullid.evidence import length_terms

    model = dict(centres={"a": math.log(100)}, spread=0.1)
    broken = model | dict(mix=(0.03, 0.2, 0.25, 0.35))
    ratio = lambda mm: length_terms(broken, mm)["a"] / length_terms(model, mm)["a"]  # noqa: E731
    assert (
        ratio(65) > 2 > ratio(100)
        and length_terms(broken, 65)["a"] > length_terms(broken, 154)["a"]
    )
    assert length_terms(model | dict(mix=(0.05, 0, 0, 0)), 90) == length_terms(model, 90)


def test_a_place_opens_the_world_list(table):
    from skullid import identify
    from skullid.place import Places

    fitted = dict(centre=np.zeros(4), matrix=np.eye(4), names=np.array(NAMES), directions=np.eye(4), sides=np.array(["side"] * 4), blend=16.0)  # fmt: skip
    lengths = dict(
        centres={
            COYOTE: math.log(200),
            FOX: math.log(140),
            STOAT: math.log(42),
            MINK: math.log(61),
        },
        spread=0.1,
    )
    plain = dict(
        sharpness=16, threshold=-9, refusal="similarity", outside=[COYOTE], margin=-0.1
    )
    settings = plain | dict(world=dict(few=[], limits=(0.6, 0.9, 0.58), lengths=lengths))
    places, x = Places(table), [0.72, 0, 0, 0.68]
    without = identify.answer(fitted, settings, x)
    assert COYOTE not in dict(without.species) and without.sure_of == () and not without.place
    west, east = (
        identify.answer(fitted, settings, x, spot=places.find(p)) for p in ("Texas", "Denmark")
    )
    assert west.species[0][0] == COYOTE and east.species[0][0] == FOX
    assert (
        east.sure_of[:2] == ("species", FOX)
        and "Red fox" in east.text()
        and east.place == "Denmark"
    )
    assert (
        identify.answer(fitted, settings, x, mm=205, spot=places.find("Texas")).species[0][1]
        > west.species[0][1]
    )
    with pytest.raises(ValueError, match="northern list"):
        identify.answer(fitted, plain, x, spot=places.find("Texas"))


def test_a_later_layer_adds_names_and_leaves_the_old_ones_alone(table, tmp_path):
    from skullid import identify
    from skullid.place import Places

    old = [COYOTE, FOX, MINK]
    layer = lambda names, directions: dict(  # noqa: E731
        centre=np.zeros(4), matrix=np.eye(4), names=np.array(names), directions=directions,
        offsets=np.zeros(len(names)), sides=np.array(["side"] * len(names)), blend=16.0,
    )  # fmt: skip
    first = layer(old, np.eye(4)[:3])
    # The later layer mixes the old names up and scores everything lower.
    second = layer([*old, STOAT], np.eye(4)[[1, 0, 2, 3]] - 0.3)
    centres = dict.fromkeys([*old, STOAT], 4.0)
    world = dict(few=[], limits=(0.6, 0.9, 0.58), lengths=dict(centres=centres, spread=0.1))
    how = dict(sharpness=16, threshold=-9, refusal="similarity", outside=[COYOTE], margin=-0.1)
    both = first | {f"later_{k}": v for k, v in second.items()}
    path = tmp_path / "later.npz"
    identify.save(path, both, "bioclip2", **how, world=world | dict(kept=old))
    fitted, settings = identify.load(path)
    spot = Places(table).find("Denmark")

    def scores(x, f=fitted):
        return identify.seen(f, settings, np.array(x), wide=True)[0]

    fox, stoat = [0.3, 0.9, 0, 0.3], [0.1, 0.3, 0, 0.9]
    alone = scores(fox, first)
    assert {k: scores(fox)[k] for k in old} == alone and STOAT not in alone
    assert max(scores(fox), key=scores(fox).get) == FOX
    assert max(scores(stoat), key=scores(stoat).get) == STOAT
    # The stoat leads the best old name by as much as it does in the later layer.
    lead = scores(stoat)[STOAT] - scores(stoat)[FOX]
    assert lead == pytest.approx(0.6 / np.linalg.norm(stoat))
    assert identify.answer(fitted, settings, stoat, spot=spot).species[0][0] == STOAT
    without = identify.answer(fitted, settings, fox)
    assert without.species == identify.answer(first, settings, fox).species


def test_every_name_of_the_world_list_has_words_and_a_family():
    from skullid.species import SPECIES, common, family, world

    held = world()
    assert set(SPECIES) <= set(held) and len({v[0] for v in held.values()}) >= 772
    assert all(species and english and kin for species, english, kin in held.values())
    assert held["Microtus oeconomus"][0] == "Alexandromys oeconomus"
    assert (
        common("Procyon lotor") == "northern raccoon"
        and family("Neogale vison", True) == "mustelids"
    )


def test_the_box_around_an_outline_holds_the_biggest_piece():
    from PIL import Image

    from skullid.crop import around

    a = np.zeros((100, 200), np.uint8)
    a[20:60, 50:150], a[90:95, 0:5] = 255, 255  # a skull and a leaf
    assert around(Image.fromarray(a), (400, 200)) == [88, 28, 312, 132]
    assert around(Image.fromarray(a * 0), (400, 200)) is None


def test_windows_along_a_skull_overlap_and_reach_both_ends():
    from PIL import Image

    from skullid.looks import windows

    im = Image.fromarray(np.tile(np.arange(200, dtype=np.uint8), (50, 1))).convert("RGB")
    found = [np.asarray(w)[0, :, 0] for w in windows(im)]
    assert [len(w) for w in found] == [80] * 4
    assert found[0][0] == 0 and found[-1][-1] == 199 and found[1][0] < found[0][-1]


def test_a_map_tile_is_read_without_a_library(monkeypatch):
    import sys

    sys.path.insert(0, "experiments/E019-breadth")
    pytest.importorskip("requests")
    from maps import points

    number = lambda v: bytes([v]) if v < 128 else bytes([v & 127 | 128]) + number(v >> 7)  # noqa: E731
    field = lambda n, data: number(n << 3 | 2) + number(len(data)) + data  # noqa: E731
    dot = field(2, number(0) + number(0)) + field(4, number(9) + number(20) + number(40))
    layer = (
        field(2, dot)
        + field(3, b"total")
        + field(4, number(4 << 3) + number(300))
        + number(5 << 3)
        + number(512)
    )
    assert list(points(field(3, layer))) == [(10, 20, 300)]


def test_two_places_of_one_photograph_count_as_one():
    from PIL import Image

    from skullid import identify

    im, marks = Image.new("RGB", (200, 100)), {}
    it = identify.Identifier.__new__(identify.Identifier)
    it.settings, it.masker = dict(second_box=0.65), object()
    it.cut = lambda _, whole: marks["alpha"]
    alpha = np.zeros((100, 200), np.uint8)
    alpha[20:80, 20:100] = 255
    marks["alpha"] = Image.fromarray(alpha)

    def first(box):
        with pytest.MonkeyPatch.context() as m:
            m.setattr(identify, "propose", lambda *_: box)
            return it.places(im)

    assert first([15, 15, 105, 85]) == [[15, 15, 105, 85]]  # they agree, so one look is enough
    ruler = [0, 85, 200, 100]
    assert first(ruler) == [
        [15, 15, 104, 84],
        ruler,
    ]  # the model that is right more often first
    it.settings = {}
    assert first(ruler) == [ruler]  # an older file asks for no second opinion

    rng = np.random.default_rng(2)
    fitted = dict(names=np.array(["Meles meles", "Vulpes vulpes"]), directions=np.eye(2), centre=np.zeros(2), matrix=np.eye(2))  # fmt: skip
    settings = dict(sharpness=5.0, agreement=0.5, threshold=0.0)
    a, b = rng.normal(size=(2, 2))
    twice = identify.answer(fitted, settings, [a, b], photo=[0, 0])
    apart = identify.answer(fitted, settings, [a, b])
    assert twice.species[0][0] == apart.species[0][0]
    assert twice.species[0][1] < apart.species[0][1]  # no surer than one photograph
    mixed = identify.answer(fitted, settings, [a, a, b], photo=[0, 0, 1])
    assert mixed.species == apart.species


def test_a_subspecies_called_dorsalis_does_not_name_the_side_of_a_picture(monkeypatch):
    monkeypatch.syspath_prepend("experiments/E019-breadth")
    from museums import side_of

    assert side_of("NMNH-USNM77009Reithrodontomyssumichrastidorsalis3") == "side"
    assert side_of("NMNH-SturniraliliumangeliDeLaTorre1966_USNM361881_Skullventral") == "below"
    assert side_of("NMNH-PerognathusamplusOsgood1900_USNM34626_Skulllateral-000001") == "side"
    assert side_of("NMNH-USNM53653Neotomamexicanatorquata1") == "above"
    assert side_of("NMNH-USNM813Sorextrowbridgiitrowbridgii10") == ""


def test_the_scale_beside_a_skull_is_read_from_a_line_or_a_ruler(monkeypatch):
    pytest.importorskip("scipy")
    monkeypatch.syspath_prepend("experiments/E019-breadth")
    from ruler import agreed, drawn, millimetres, ticks

    line = np.full((400, 900), 12, np.float32)
    line[350:352, 100:420] = 250
    assert drawn(line) == 320 and ticks(line) is None
    ruler = np.full((400, 900), 12, np.float32)
    ruler[300:380] = 220
    for i, x in enumerate(
        np.arange(20, 880, 17.4)
    ):  # a tick a millimetre, every fifth and tenth longer
        ruler[300 : 330 + 15 * (i % 5 == 0) + 15 * (i % 10 == 0), int(x) : int(x) + 3] = 30
    found, _, way = ticks(ruler)
    assert abs(found - 17.4) < 0.2 and way == "flat"
    assert drawn(ruler) is None
    assert millimetres(dict(long="640", line="320", tick="", lines="")) == 20
    assert (
        millimetres(dict(record="USNM 361882", long="640", line="320", tick="", lines="")) == 10
    )
    assert millimetres(dict(long="640", line="", tick="16", lines="3")) is None
    assert agreed(dict(above=20.0, below=20.4, side=17)) == pytest.approx(20.2)
    assert agreed(dict(above=20.0, below=41.0)) == "sides differ"


def test_light_encoders_run_at_full_speed_and_match_their_twins(tmp_path, monkeypatch):
    import hashlib
    import sys
    from types import SimpleNamespace

    from skullid import encoders

    for name, spec in encoders.SPECS.items():
        assert spec.light == name.endswith("-light")
        if spec.light:
            twin = encoders.SPECS[name.removesuffix("-light")]
            assert (spec.size, spec.stats, spec.tokens) == (twin.size, twin.stats, twin.tokens)
            assert spec.sha != twin.sha
    given = []

    class Session:
        def __init__(self, path, options, providers):
            given.append(getattr(options, "graph_optimization_level", "full speed"))

        def get_inputs(self):
            return [SimpleNamespace(name="image")]

    runtime = SimpleNamespace(
        SessionOptions=SimpleNamespace,
        InferenceSession=Session,
        GraphOptimizationLevel=SimpleNamespace(ORT_DISABLE_ALL="lean"),
    )
    monkeypatch.setitem(sys.modules, "onnxruntime", runtime)
    path = tmp_path / "weights.onnx"
    path.write_bytes(b"made up")
    sha = hashlib.sha256(b"made up").hexdigest()
    for light in (False, True):
        monkeypatch.setitem(
            encoders.SPECS, "made-up", encoders.Spec(sha, 8, encoders.CLIP, False, light)
        )
        encoders.Encoder("made-up", path)
    assert given == ["lean", "full speed"]


def test_a_smaller_outline_keeps_the_shape_of_the_picture():
    from skullid.outline import shape

    assert shape((1024, 678), False) == (1024, 672)
    assert shape((1024, 678), False, 512) == (512, 352)
    assert shape((3000, 40), False, 512) == (512, 32)
    assert shape((1024, 678), True, 512) == (512, 512)


def test_the_faster_bent_look_gives_the_same_numbers():
    torch = pytest.importorskip("torch")
    ops = pytest.importorskip("torchvision.ops")
    from skullid.outline import bent

    draw = torch.Generator().manual_seed(1)
    x, bias = torch.randn(2, 8, 33, 20, generator=draw), torch.randn(5, generator=draw)
    for k, pad in ((1, 0), (3, 1), (7, 3)):
        offset = torch.randn(2, 2 * k * k, 33, 20, generator=draw) * 4
        mask, weight = torch.rand(2, k * k, 33, 20), torch.randn(5, 8, k, k, generator=draw)
        how = dict(padding=(pad, pad), mask=mask)
        old = ops.deform_conv2d(x, offset, weight, bias, **how)
        assert torch.allclose(old, bent(x, offset, weight, bias, **how), atol=1e-3)


def test_the_model_file_chooses_how_skulls_are_cut_out():
    from PIL import Image

    from skullid.identify import Identifier

    asked, im = [], Image.new("RGB", (2000, 1000))
    some = Identifier.__new__(Identifier)
    some.members, some.device = [dict(cutter="large")], "cpu"
    some.cutters = {
        k: lambda x, long, k=k: asked.append((k, x.size, long)) or Image.new("L", x.size)
        for k in ("large", "small")
    }
    some.settings = {}
    assert some.cut(im).size == some.cut(im, whole=True).size == (640, 320)
    assert asked == [("large", (1024, 512), 1024)] * 2
    some.settings = dict(outlines=dict(whole=["large", 768], skull=["small", 512]))
    some.cut(im)
    some.cut(im, whole=True)
    assert asked[2:] == [("small", (1024, 512), 512), ("large", (1024, 512), 768)]
    some.device = "mps"  # a graphics chip is quick enough for the full outline
    some.cut(im)
    assert asked[4:] == [("large", (1024, 512), 1024)]


def test_a_species_split_off_under_the_same_records_does_not_empty_the_map_of_the_other(
    monkeypatch,
):
    pytest.importorskip("scipy")
    monkeypatch.syspath_prepend("experiments/E019-breadth")
    from place import apart

    maps = np.zeros((5, 4, 4), np.float32)
    maps[0], maps[1] = 9, 9  # GBIF files the cottontail of Arizona under the common one
    maps[2], maps[3, 0] = 5, 5  # but it knows which wildcats are African
    known = {
        "Sylvilagus floridanus": {"part_of": None},
        "Sylvilagus holzneri": {"part_of": "Sylvilagus floridanus"},
        "Felis silvestris": {"part_of": None},
        "Felis lybica": {"part_of": "Felis silvestris"},
        "Felis cafra": {"part_of": "Felis silvestris"},
    }
    maps[4] = 5
    apart(maps, {k: i for i, k in enumerate(known)}, known)
    assert maps[0].sum() == 144 and maps[1].sum() == 0
    assert maps[2].sum() == 60 and maps[3].sum() == 20 and maps[4].sum() == 0


def test_a_job_of_kaggle_runs_here_and_leaves_what_it_wrote(tmp_path, monkeypatch):
    import json
    import sys

    from skullbench import cloud

    jobs, copies = tmp_path / "jobs", tmp_path / "copies"
    (copies / "crops").mkdir(parents=True)
    (copies / "crops" / "a.txt").write_text("skull")
    jobs.mkdir()
    (jobs / "jobs.json").write_text(
        json.dumps(dict(look=dict(after=["crops"], modules=["skullid/species.py"])))
    )
    (jobs / "look.py").write_text(
        "from pathlib import Path\n"
        'said = next(Path("/kaggle/input/skull-crops").rglob("a.txt")).read_text()\n'
        'Path("/kaggle/working/said.txt").write_text(said + os.environ["JOB"])\n'
    )
    cloud.here(jobs, "look", dict(least=3), copies, sys.executable)
    assert (copies / "look" / "said.txt").read_text() == 'skull{"least": 3}'
    assert not (copies / ".here" / "look").exists()
    with pytest.raises(SystemExit, match="exists"):
        cloud.here(jobs, "look", {}, copies, sys.executable)


def test_threads_give_the_same_batches_in_the_same_order():
    from skullbench.gpu import threaded

    pictures = [np.full((1, 2), i) for i in range(23)]
    found = list(threaded(pictures, 3, threads=2))
    assert [len(b) for b in found] == [3] * 7 + [2]
    assert (np.concatenate(found)[:, 0, 0] == np.arange(23)).all()


def test_a_species_with_many_museum_pictures_gives_every_skull_a_turn(monkeypatch):
    monkeypatch.syspath_prepend("experiments/E019-breadth")
    from museums import in_turn

    row = lambda name, record, side: dict(name=name, label="Mus", record=record, side=side)  # noqa: E731
    many = [row(f"a{i}", "1", "above") for i in range(5)] + [row("a9", "1", "below")]
    some = in_turn([*many, row("b0", "2", "side"), row("c0", "3", "side")], 4)
    assert [r["name"] for r in some] == ["a0", "b0", "c0", "a9"]
    assert set(some[0]) == {"name", "label", "record", "side"}
    # Pictures judged later fill what is left, and none comes twice
    later = in_turn([*many, row("d0", "4", "side")], 5, some)
    assert [r["name"] for r in later] == ["d0"]


def test_an_encoder_runs_on_a_chip_only_when_both_of_its_files_are_there(tmp_path):
    from skullid.chip import files
    from skullid.encoders import SPECS

    trunk, top = (file for file, _ in SPECS["bioclip25-grey-light"].chip)
    assert SPECS["bioclip25-grey"].chip == SPECS["bioclip25-grey-light"].chip
    assert SPECS["bioclip25-colour"].chip[0] == SPECS["bioclip25-grey"].chip[0]
    (tmp_path / f"{trunk}.safetensors").touch()
    assert files("bioclip25-grey-light", tmp_path) is None
    (tmp_path / f"{top}.safetensors").touch()
    assert [p.stem for p in files("bioclip25-grey-light", tmp_path)] == [trunk, top]
    assert files("bioclip2", tmp_path) is None


def test_the_image_half_of_a_clip_is_counted_as_its_authors_do():
    torch = pytest.importorskip("torch")
    open_clip = pytest.importorskip("open_clip")
    from skullid.chip import sight

    torch.manual_seed(0)
    cfg = dict(image_size=28, patch_size=14, width=64, layers=2, heads=2, mlp_ratio=4.0)
    model = open_clip.transformer.VisionTransformer(output_dim=16, **cfg).eval()
    x = torch.randn(3, 3, 28, 28)
    with torch.no_grad():
        assert torch.allclose(sight(model.state_dict(), x, heads=2), model(x), atol=1e-5)


@pytest.mark.parametrize("name", ["vit_small_patch16_dinov3", "vit_huge_plus_patch16_dinov3"])
def test_dinov3_is_counted_as_its_authors_do(name):
    torch = pytest.importorskip("torch")
    timm = pytest.importorskip("timm")
    from skullid.chip import gaze

    torch.manual_seed(0)
    how = dict(pretrained=False, depth=2, img_size=48, num_classes=0)
    model = timm.create_model(name, **how).eval()
    x = torch.randn(3, 3, 48, 48)
    with torch.no_grad():
        seen = model.forward_features(x)
        parts = seen[:, 0], seen[:, 5:].mean(1)
        want = torch.cat([torch.nn.functional.normalize(v, dim=-1) for v in parts], 1)
        assert torch.allclose(gaze(model.state_dict(), x), want, atol=1e-5)


def test_training_on_a_laptop_rests_before_the_battery_is_empty():
    from skullbench.tune import charge, rest

    assert (
        charge(" -InternalBattery-0 (id=1)\t88%; charging; (no estimate) present: true") == 88
    )
    assert charge("Now drawing from 'AC Power'") is None
    said, waited, left = [], [], iter([29, 29, 45, 61])
    rest(lambda *a: said.append(a), ask=lambda: next(left), wait=waited.append)
    assert len(waited) == 2 and len(said) == 2
    rest(lambda *a: said.append(a), ask=lambda: 30)
    assert len(said) == 2


def test_an_archive_is_read_under_the_name_that_kaggle_leaves_alone(tmp_path):
    from skullbench.photos import Shards, index, nearby, read

    shards = Shards(tmp_path / "in" / "outline")
    (tmp_path / "in").mkdir(exist_ok=True)
    shards.add("outline/a.png", b"skull")
    shards.close()
    path = next((tmp_path / "in").glob("*.tar"))
    path.rename(path.with_suffix(".pack"))
    where = index(nearby(tmp_path / "in", tmp_path / "out"))
    assert read(where["outline/a.png"]) == b"skull"


def test_a_layer_does_not_stop_before_it_has_learned():
    """With 5,616 classes the first step was below the tolerance, and two layers stayed what they were at the start."""
    from skullid import layer

    rng = np.random.default_rng(0)
    target = np.arange(60) % 3
    z = np.eye(3)[target] + rng.normal(0, 0.1, (60, 3))
    how = z, target, np.full(60, 1 / 60), np.zeros((3, 3)), 1e-4
    eager, full = layer.train(*how, tolerance=1e9), layer.train(*how, rounds=layer.LEAST + 1)
    assert np.allclose(eager[0], full[0]) and np.abs(eager[0]).max() > 2


def test_both_copies_of_the_training_step_stop_alike():
    torch = pytest.importorskip("torch")
    from skullbench import wide
    from skullid import layer

    rng = np.random.default_rng(1)
    target = np.arange(60) % 3
    z, start = np.eye(3)[target] + rng.normal(0, 0.1, (60, 3)), np.zeros((3, 3))
    weight, amount = np.full(60, 1 / 60), np.full(3, 1e-4)
    w, _ = wide.train(
        torch.tensor(z, dtype=torch.float32),
        target,
        weight,
        torch.zeros(3, 3),
        amount,
        tolerance=1e9,
    )
    assert np.allclose(
        w.numpy(), layer.train(z, target, weight, start, amount, tolerance=1e9)[0], atol=1e-3
    )


def test_trainings_of_one_encoder_are_averaged(tmp_path):
    torch = pytest.importorskip("torch")
    from skullbench.tune import averaged

    for i, v in enumerate((1.0, 2.0, 6.0)):
        torch.save({"a": torch.full((2,), v).half()}, tmp_path / f"{i}.pt")
    assert averaged([tmp_path / f"{i}.pt" for i in range(3)])["a"].tolist() == [3.0, 3.0]
    torch.save({"b": torch.zeros(2)}, tmp_path / "other.pt")
    with pytest.raises(ValueError):
        averaged([tmp_path / "0.pt", tmp_path / "other.pt"])


def test_more_raccoons_are_not_drawn_more_often():
    from skullbench.tune import chances

    def rows(n):
        return [
            dict(label=k, world="finds", trust=1)
            for k in ["Procyon lotor"] * n + ["Nasua nasua"] * 100
        ]

    few, many = (
        chances(rows(500), 0.5, 0.6, 2.0, enough=500),
        chances(rows(7000), 0.5, 0.6, 2.0, enough=500),
    )
    assert few[:500].sum() == pytest.approx(many[:7000].sum())
    assert chances(rows(7000), 0.5, 0.6, 2.0)[:7000].sum() > many[:7000].sum() * 1.1


def test_one_person_has_one_code_in_every_set(tmp_path):
    """Two codes for one person let 152 people of a locked test teach with their older photographs."""
    (tmp_path / "old").mkdir()
    old = dict(key="a", record="5", catalog="observer 77")
    (tmp_path / "old" / "records.json").write_text(
        json.dumps([old, dict(key="b", record="6", catalog="RMNH.1")])
    )
    same, before, now = sets.codes(tmp_path), digest("observer 77")[:12], digest("77")[:12]
    assert same == {before: now} and sets.person(old) == now == sets.person(dict(finder=now))
    locked = [dict(finder=now, record="9")]
    sets.apart(
        [dict(name="x", who="other", record=""), dict(name="y", who="third", record="8")],
        locked,
        same,
    )
    for teacher in (
        dict(name="x", who=before, record="5"),
        dict(name="y", who="other", record="9"),
    ):
        with pytest.raises(ValueError, match="1 teachers"):
            sets.apart([teacher], locked, same)


def test_every_machine_measures_a_training_alike():
    from types import SimpleNamespace

    from skullbench.tune import measured

    row = lambda n, k, f: dict(name=n, label=k, family=f, view="below", role="check")  # noqa: E731
    fox, badger = row("a", "Vulpes vulpes", "Canidae"), row("b", "Meles meles", "Mustelidae")
    lion = row("c", "Panthera leo", "Felidae")
    ready = SimpleNamespace(
        rows=[fox, badger, lion], check=[fox, badger], others=[lion], where=dict(a=0, b=1, c=2),
        names=[["Meles meles", "Panthera leo", "Vulpes vulpes"]],
    )  # fmt: skip
    # The badger looks most like a lion, which is not among the northern names
    heads = np.array([[0.1, 0.2, 0.9], [0.5, 0.8, 0.1], [0.0, 0.9, 0.3]])
    batches = lambda places: [np.array(places[:2]), np.array(places[2:])]  # noqa: E731
    named = lambda x: heads[x]  # noqa: E731
    told, kept = measured(
        ready, dict(broad=True), lambda p: [x for x in batches(p) if len(x)], named
    )
    assert told["right"] == 2 and told["every"] == 2
    assert kept[1] == ["b", "Meles meles", "Meles meles", "Panthera leo"]
    told, kept = measured(ready, {}, lambda p: [x for x in batches(p) if len(x)], named)
    assert told["right"] == 2 and "every" not in told and kept == []


def test_no_reader_of_pictures_outlives_the_training():
    """One that did held the output open, and the job on the TPU waited for it until its time was up."""
    import subprocess
    import sys

    pytest.importorskip("torch")
    code = (
        "import time; from torch.utils.data import DataLoader; from skullbench.chips import leave\n"
        "class Slow:\n"
        "    __len__ = lambda s: 10**6\n"
        "    def __getitem__(s, i): time.sleep(0.01 if i < 4 else 30); return i\n"
        "data = iter(DataLoader(Slow(), 2, num_workers=2, multiprocessing_context='fork')); next(data); leave(data)"
    )
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, timeout=25)
    assert done.returncode == 0


def test_a_short_batch_keeps_the_shape_of_the_others():
    torch = pytest.importorskip("torch")
    from skullbench.chips import filled

    x = np.arange(12).reshape(3, 4)
    assert filled(x, 5).shape == (5, 4) and torch.equal(filled(x, 5)[3], torch.as_tensor(x[0]))
    assert filled(x, 3).shape == (3, 4)
