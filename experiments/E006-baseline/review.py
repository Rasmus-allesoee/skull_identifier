"""Write a private, offline specimen browser from scored rows. No model input."""

import csv
import html
import io
from base64 import b64encode

from panel6 import OUT, RESULTS, checked, read_crop


def render():
    yield """<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Skull AI · E006 review</title>
    <style>
    body{margin:4vw auto;max-width:1180px;padding:0 20px;background:#f6f5ef;color:#162f32;font:16px/1.5 system-ui}
    h1{font:2.5rem Georgia;margin:.4em 0} p{max-width:78ch} summary{cursor:pointer;font-weight:650;padding:1em 0}
    section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(320px,100%),1fr));gap:18px}
    article{background:white;border-radius:10px;padding:14px;max-width:480px}
    img{background:#050606;width:100%;height:190px;object-fit:contain}
    small{color:#405e60} b{color:#a53611} h3{margin:6px 0;font:italic 1.4rem Georgia}
    </style>
    <small>SKULL AI &nbsp; / &nbsp; E006 &nbsp; / &nbsp; PRIVATE DEVELOPMENT REVIEW</small>
    <h1>Palatal skull predictions</h1>
    <p>Each panel starts with the mistakes. The heading on each card gives the museum label.
    Rank refers to that label among the crop predictions. The background prediction uses only two upper corners.
    These are the same specimens under different splits. No calibrated probabilities.</p>"""
    with (RESULTS / "predictions.csv").open() as f:
        rows = list(csv.DictReader(f))
    records = {r["key"]: r for r in checked()}
    for name, title in [
        ("pooled", "Three folds · ten species"),
        ("transfer", "Opposite collection · nine species"),
    ]:
        group = [r for r in rows if r["protocol"] == name]
        hits = sum(r["crop"] == r["label"] for r in group)
        state = "open" if name == "pooled" else ""
        yield f"<details {state}><summary>{title} · {hits}/{len(group)} correct</summary><section>"
        for r in sorted(group, key=lambda v: (-int(v["crop_rank"]), v["label"])):
            im = read_crop(records[r["group"]])
            im.thumbnail((680, 420))
            buf = io.BytesIO()
            im.save(buf, format="JPEG", quality=94)
            src = b64encode(buf.getvalue()).decode()
            tag = "span" if r["crop_rank"] == "1" else "b"
            v = {k: html.escape(s) for k, s in r.items()}
            yield f"""<article><img alt="Palatal crop" src="data:image/jpeg;base64,{src}">
            <small>{v["collection"]} · {v["group"]} · held out {v["held_out"]}</small>
            <h3>{v["label"]}</h3>
            <{tag}>Crop · {v["crop"]} (rank {v["crop_rank"]})</{tag}><br>
            Background · {v["background"]}<br>Majority · {v["majority"]}</article>"""
        yield "</section></details>"
    yield "</html>"


if __name__ == "__main__":
    (OUT / "review.html").write_text("\n".join(render()), encoding="utf-8")
