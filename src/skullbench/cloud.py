"""Run one of our scripts on a private Kaggle machine and bring back what it wrote.

python -m skullbench.cloud run JOBS NAME [KEY=VALUE...] | status JOBS NAME | log JOBS NAME
python -m skullbench.cloud get JOBS NAME FOLDER [PATTERN] | quota
python -m skullbench.cloud here JOBS NAME [KEY=VALUE...]   the same job on this computer
JOBS is a folder with one script per job and a jobs.json that says what each one needs. A run gets
the script, the modules it lists from src and its settings, all inside one file. Everything is private. The
token stays in ~/.kaggle and the account name never enters this repository.

here runs the unchanged script on this computer. Its inputs are the copies in runs/kaggle, one folder for every job or
dataset, and what it writes lands in runs/kaggle under its own name, as if it had been fetched. It needs the Python of .local/torch.
"""

import base64
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

KAGGLE = Path(os.environ.get("KAGGLE_CLI", ".local/kaggle/bin/kaggle"))
MACHINES = dict(gpu="NvidiaTeslaT4", tpu="TpuV5E8", cpu="")
PREFIX = "skull-"
SOURCE = Path("src")
COPIES = Path("runs/kaggle")
PYTHON = Path(".local/torch/bin/python")
HEAD = '''import base64, io, os, pathlib, sys, tarfile
HOME = pathlib.Path("/kaggle/working/code")
HOME.mkdir(parents=True, exist_ok=True)
tarfile.open(fileobj=io.BytesIO(base64.b64decode("""{packed}"""))).extractall(HOME)
sys.path.insert(0, str(HOME))
os.environ["JOB"] = {settings!r}
'''


def call(*args):
    done = subprocess.run([str(KAGGLE), *args], capture_output=True, text=True)
    text = "\n".join(x for x in (done.stdout + done.stderr).splitlines() if x.strip())
    if done.returncode:
        raise SystemExit(text)
    return text


def user():
    return re.search(r"username: (\S+)", call("config", "view"))[1]


def pack(modules):
    """The listed packages or files of src as text that a script can carry."""
    held = io.BytesIO()
    with tarfile.open(fileobj=held, mode="w:xz") as tar:
        for m in sorted(modules):
            path = SOURCE / m
            for p in sorted(path.glob("*.py")) if path.is_dir() else [path]:
                tar.add(p, p.relative_to(SOURCE).as_posix())
    return base64.b64encode(held.getvalue()).decode()


def job(folder, name):
    return json.loads((Path(folder) / "jobs.json").read_text())[name]


def script(folder, name, settings):
    """One file that unpacks our modules, states its settings and then does the work."""
    asked = job(folder, name)
    settings = asked.get("settings", {}) | settings
    head = HEAD.format(packed=pack(asked.get("modules", [])), settings=json.dumps(settings))
    return head + (Path(folder) / asked.get("script", name + ".py")).read_text()


def describe(folder, name, owner):
    """What Kaggle needs to know. Inputs are our own datasets and the output of earlier jobs."""
    asked = job(folder, name)
    machine = asked.get("machine", "cpu")
    title = PREFIX + name
    return dict(
        id=f"{owner}/{title}",
        title=title,
        code_file="job.py",
        language="python",
        kernel_type="script",
        is_private="true",
        enable_gpu=str(machine == "gpu").lower(),
        enable_tpu=str(machine == "tpu").lower(),
        enable_internet="true",
        machine_shape=MACHINES[machine],
        dataset_sources=[f"{owner}/{PREFIX}{d}" for d in asked.get("datasets", [])],
        kernel_sources=[f"{owner}/{PREFIX}{k}" for k in asked.get("after", [])],
        competition_sources=[],
        model_sources=[],
    )


def run(folder, name, settings):
    with tempfile.TemporaryDirectory() as place:
        place = Path(place)
        (place / "job.py").write_text(script(folder, name, settings))
        (place / "kernel-metadata.json").write_text(json.dumps(describe(folder, name, user())))
        hours = job(folder, name).get("hours", 1)
        return call("kernels", "push", "-p", str(place), "-t", str(int(hours * 3600)))


def here(folder, name, settings, copies=COPIES, python=PYTHON):
    """Run a job on this computer, in a folder that looks like a machine of Kaggle. A failed run leaves its folder to look at."""
    asked, copies = job(folder, name), Path(copies).resolve()
    place, out = copies / ".here" / name, copies / name
    sources = [*asked.get("datasets", []), *asked.get("after", [])]
    missing = [k for k in sources if not (copies / k).is_dir()]
    if missing or out.exists():
        raise SystemExit(f"{out} exists" if out.exists() else f"Not copied yet: {missing}")
    if place.exists():
        shutil.rmtree(place)
    (place / "input").mkdir(parents=True)
    (place / "working").mkdir()
    for (
        k
    ) in sources:  # a copy that shares its blocks on a Mac, so it takes neither time nor room
        flags = "-Rc" if sys.platform == "darwin" else "-R"
        subprocess.run(["cp", flags, copies / k, place / "input" / f"{PREFIX}{k}"], check=True)
    text = script(folder, name, settings)
    for theirs, ours in (("/kaggle/", f"{place}/"), ("/tmp/photos", f"{place}/photos")):
        text = text.replace(theirs, ours)
    if (
        sys.platform == "darwin"
    ):  # helpers begin where the script stands, as on Linux, and not with the whole script again
        text = 'import multiprocessing\nmultiprocessing.set_start_method("fork")\n' + text
    (place / "job.py").write_text(text)
    python = Path(python).absolute()
    ours = dict(PATH=f"{python.parent}:{os.environ['PATH']}", PYTHONUNBUFFERED="1")
    done = subprocess.run([python, place / "job.py"], cwd=place, env=os.environ | ours)
    if done.returncode:
        raise SystemExit(f"{name} failed, see {place}")
    shutil.rmtree(place / "working" / "code", ignore_errors=True)
    (place / "working").rename(out)
    shutil.rmtree(place)
    return f"{name} is done, see {out}"


def values(words):
    """KEY=VALUE pairs, where a value is read as JSON when it can be."""
    out = {}
    for w in words:
        k, v = w.split("=", 1)
        try:
            out[k] = json.loads(v)
        except json.JSONDecodeError:
            out[k] = v
    return out


if __name__ == "__main__":
    mode, *rest = sys.argv[1:]
    if mode == "quota":
        print(call("quota"))
    elif mode == "run":
        print(run(rest[0], rest[1], values(rest[2:])))
    elif mode == "here":
        print(here(rest[0], rest[1], values(rest[2:])))
    else:
        name = f"{user()}/{PREFIX}{rest[1]}"
        if mode == "status":
            print(re.search(r'status "\w*?\.?(\w+)"', call("kernels", "status", name))[1])
        elif mode == "log":
            print(call("kernels", "logs", name))
        elif mode == "get":
            pattern = ["--file-pattern", rest[3]] if rest[3:] else []
            Path(rest[2]).mkdir(parents=True, exist_ok=True)
            print(call("kernels", "output", name, "-p", rest[2], "-o", "-q", *pattern))
        else:
            raise SystemExit(__doc__)
