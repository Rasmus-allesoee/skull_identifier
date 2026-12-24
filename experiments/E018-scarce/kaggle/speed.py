"""Where the seconds of a training step go on a T4, and which small change makes it faster. Runs on noise."""

import json
import os
import subprocess
import time

subprocess.run("pip install -q open_clip_torch", shell=True, check=True)
import torch  # noqa: E402

from skullbench import gpu  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
start = time.time()
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
print(torch.__version__, torch.cuda.device_count(), torch.cuda.get_device_name(0), os.cpu_count(), "cores")
visual = gpu.visual("bioclip25", 224)
say("loaded", type(visual.transformer.resblocks[0]).__name__, type(visual.transformer.resblocks[0].attn).__name__)
here = torch.device("cuda", 0)
visual = visual.to(here)


def timed(name, step, many, rounds=6):
    for _ in range(2):
        step()
    torch.cuda.synchronize()
    begin = time.time()
    for _ in range(rounds):
        step()
    torch.cuda.synchronize()
    say(name, round(many * rounds / (time.time() - begin), 1), "images/s", round(torch.cuda.max_memory_allocated() / 1e9, 1), "GB")


half = visual.half().eval()
for many in (32, 96):
    x = torch.randn(many, 3, 224, 224, device=here).half()

    def look(x=x):  # noqa: B006
        with torch.inference_mode():
            half(x)

    timed(f"look fp16 batch {many}", look, many)
visual = visual.float().train()
blocks = list(visual.transformer.resblocks)
for p in visual.parameters():
    p.requires_grad = False
for b in blocks[20:]:
    for p in b.parameters():
        p.requires_grad = True
visual.proj.requires_grad = True
x = torch.randn(32, 3, 224, 224, device=here)


def learn():
    with torch.autocast("cuda", torch.float16):
        z = visual(x)
    (z.float().pow(2).mean() * 1024).backward()
    visual.zero_grad(set_to_none=True)


timed("learn as now", learn, 32)
# The still blocks need no graph and no autocast, so half precision all the way through should do.
for b in blocks[:20]:
    b.half()


class Still(torch.nn.Module):
    """A block in half precision without a graph."""

    def __init__(self, block):
        super().__init__()
        self.block = block

    def forward(self, x, *a, **k):
        with torch.no_grad(), torch.autocast("cuda", enabled=False):
            return self.block(x.half(), *a, **k)


for i in range(20):
    visual.transformer.resblocks[i] = Still(blocks[i])
timed("learn, still blocks in half", learn, 32)
try:
    for i in range(32):
        visual.transformer.resblocks[i].compile()
    timed("the same, compiled", learn, 32)
except Exception as e:
    say("compile", repr(e)[:300])
