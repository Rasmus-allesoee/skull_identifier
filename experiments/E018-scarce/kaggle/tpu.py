"""How fast one training step of our encoder is on Kaggle's TPU, and whether its machine has what the code needs.

First says what is installed. Then every chip trains the last blocks of BioCLIP 2.5 on noise with the losses of skullbench.tune.
"""

import importlib
import json
import os
import subprocess
import sys
import time

SETTINGS = json.loads(os.environ["JOB"])
print("cores", os.cpu_count(), "memory", round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1e9), "GB", flush=True)
for name in ("torch", "torch_xla", "jax", "timm", "open_clip"):
    try:
        print(name, importlib.import_module(name).__version__, flush=True)
    except Exception as e:
        print(name, "missing", repr(e)[:160], flush=True)
print(subprocess.run("pip install -q open_clip_torch 2>&1 | tail -2; pip list 2>/dev/null | grep -i 'torch\\|xla\\|jax\\|libtpu'", shell=True, capture_output=True, text=True).stdout, flush=True)

PART = '''
import json, os, sys, time
sys.path.insert(0, "/kaggle/working/code")
import torch, torch_xla, torch_xla.core.xla_model as xm, torch_xla.distributed.xla_multiprocessing as xmp
SETTINGS = json.loads(os.environ["JOB"])

def work(rank):
    from skullbench import gpu
    from skullbench.tune import groups
    here = xm.xla_device()
    torch.manual_seed(0)
    class Named(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.visual = gpu.visual(SETTINGS["encoder"], 224)
            self.heads = torch.nn.ParameterList([torch.nn.Parameter(torch.randn(n, self.visual.output_dim) * 0.02) for n in (675, 300, 90)])
        def forward(self, x):
            u = torch.nn.functional.normalize
            z = u(self.visual(x), dim=-1)
            return [20.0 * z @ u(h, dim=-1).T for h in self.heads]
    model = Named().to(here)
    best = torch.optim.AdamW(groups(model, SETTINGS["blocks"], 2e-5, 0.8, 1e-3), betas=(0.9, 0.98))
    for batch in SETTINGS["batches"]:
        x = torch.randn(batch, 3, 224, 224, device=here)
        y = [torch.randint(0, n, (batch,), device=here) for n in (675, 300, 90)]
        for step in range(24):
            if step == 8:
                xm.mark_step(); xm.wait_device_ops(); start = time.time()
            with torch.autocast("xla", dtype=torch.bfloat16):
                found = model(x)
            loss = sum(torch.nn.functional.cross_entropy(f.float(), t, label_smoothing=0.1) for f, t in zip(found, y))
            loss.backward()
            xm.reduce_gradients(best)
            torch.nn.utils.clip_grad_norm_([p for g in best.param_groups for p in g["params"]], 1.0)
            best.step(); best.zero_grad(set_to_none=True); xm.mark_step()
        xm.wait_device_ops()
        if xm.get_ordinal() == 0:
            took = time.time() - start
            print("batch", batch, "x", xm.xrt_world_size(), round(16 * batch * xm.xrt_world_size() / took), "images/s", flush=True)

if __name__ == "__main__":
    xmp.spawn(work, start_method="spawn")
'''
open("/kaggle/working/part.py", "w").write(PART)
start = time.time()
print("set by the machine", sorted(k for k in os.environ if "TPU" in k or "XLA" in k), flush=True)
# These describe one worker for the whole machine, while every chip gets a process of its own here.
here = {k: v for k, v in os.environ.items() if k not in ("TPU_PROCESS_ADDRESSES", "CLOUD_TPU_TASK_ID", "TPU_WORKER_HOSTNAMES", "TPU_WORKER_ID")}
done = subprocess.run([sys.executable, "/kaggle/working/part.py"], env=here | dict(PJRT_DEVICE="TPU"), capture_output=True, text=True, timeout=SETTINGS["seconds"])
print(done.stdout[-3000:], done.stderr[-3500:], done.returncode, round(time.time() - start), "s", flush=True)
