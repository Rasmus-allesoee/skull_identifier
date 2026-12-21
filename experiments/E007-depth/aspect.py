"""Post-hoc control using only the normalized width and height of corner inputs."""

from compare import evaluate
from freeze import HERE, RESULTS, background, lock, reviewed, write

if __name__ == "__main__":
    records, images = reviewed()
    if lock(records) != (HERE / "groups.sha256").read_text().strip():
        raise ValueError("Panel mismatch")
    features = {key: {"aspect": background(im).size} for key, im in images.items()}
    summary, _, _ = evaluate(records, features, methods=("aspect",))
    write(RESULTS / "aspect.csv", summary)
