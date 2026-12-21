"""Private offline companion. Review images are outputs only."""

import base64
import csv
import html
import io

from PIL import Image
from study import HERE, OUT, RESULTS, panel, variants


def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def image(im, caption):
    thumb = im.copy()
    thumb.thumbnail((600, 380))
    buf = io.BytesIO()
    thumb.save(buf, format="PNG")
    data = base64.b64encode(buf.getvalue()).decode()
    return f'<figure><img alt="{caption}" src="data:image/png;base64,{data}"><figcaption>{caption}</figcaption></figure>'


def page():
    yield """<!doctype html><html lang="en"><meta charset="UTF-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Skull AI · E008 mask review</title>
    <style>
    body{margin:4vw auto;max-width:1180px;padding:0 20px;background:#f6f5ef;color:#162f32;font:16px/1.5 system-ui}
    h1{font:2.5rem Georgia;margin:.4em 0} p{max-width:85ch}
    article{background:white;border-radius:10px;padding:16px;margin:20px auto}
    section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(224px,100%),1fr));gap:10px}
    img{background:#050606;width:100%;height:190px;object-fit:contain}
    figure{margin:0} small,figcaption{color:#405e60} h2{margin:6px 0;font:italic 1.4rem Georgia}
    strong{color:#a53611}summary{cursor:pointer}
    </style>
    <small>SKULL AI &nbsp; / &nbsp; E008 &nbsp; / &nbsp; PRIVATE REVIEW</small>
    <h1>Does removing background help?</h1>
    <p>Each card shows the museum label and the fraction of training selections that got that specimen right with two examples per species from the other collection. These are development results. Teal shows removed pixels for inspection only. The classifier saw black. The combined method uses the original and silhouette together.</p>
    <p>Inspection notes appear first. Expand a card to compare predictions using all available training examples.</p>"""
    _, images, _ = panel()
    notes = {r["group"]: r["note"] for r in rows(HERE / "inspection.csv")}
    paired = {(r["group"], r["depth"]): r for r in rows(RESULTS / "paired.csv")}
    combined = {(r["group"], r["depth"]): r for r in rows(RESULTS / "fusion_pairs.csv")}
    for k in sorted(images, key=lambda k: (k not in notes, paired[k, "2"]["truth"], k)):
        im = images[k]
        with Image.open(OUT / "masks" / (k + ".png")) as alpha:
            rendered = variants(im, alpha)
        binary = rendered["silhouette"].getchannel("R")
        contrast = Image.composite(im, Image.new("RGB", im.size, "#007c91"), binary)
        row = paired[k, "2"]
        yield f"<article><small>{html.escape(k)} · {html.escape(row['target'])}</small><h2>{html.escape(row['truth'])}</h2>"
        if k in notes:
            yield f"<strong>{html.escape(notes[k])}</strong>"
        yield "<section>"
        for name, method, view in [
            ("Original", "crop", im),
            ("Cutout", "segmented", contrast),
            ("Silhouette", "silhouette", rendered["silhouette"]),
            ("Grey", "grey", rendered["grey"]),
        ]:
            yield image(view, f"{name} · {float(row[method]):.1%}")
        yield f"</section><p>Original + silhouette (exploratory) · {float(combined[k, '2']['expected_hit']):.1%}</p>"
        yield "<details><summary>All available training examples</summary>"
        for m in ("crop", "segmented", "silhouette", "grey"):
            yield f"<div>{m.title()} · {html.escape(paired[k, 'all'][m + '_mode'])}</div>"
        yield f"<div>Combined · {html.escape(combined[k, 'all']['modal_prediction'])}</div></details></article>"
    yield "</html>"


if __name__ == "__main__":
    (OUT / "review.html").write_text("\n".join(page()), encoding="utf-8")
