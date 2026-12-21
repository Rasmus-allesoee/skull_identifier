# E008 · Local foreground segmentation options

Aim for automatic separation of one already cropped cranium, preserving
teeth, thin bone and actual background visible through openings. No user
prompts or remote inference. This is a practical shortlist across model
families, not an exhaustive leaderboard. Only rows in the [pilot](../../results/E008/pilot.csv)
were run here. Generic benchmark rankings cannot establish skull performance.

## Screen before acquisition

Intel i5-1038NG7, four physical cores, 16 GiB RAM, 18 GiB disk free.
Use existing ONNX Runtime CPU 1.23.2 with two threads, one image at a time.
Prefer a 320-square graph first. A 1024-square input has over ten times as
many pixels even before architecture differences. Inspect public artifact
metadata, access and model terms separately from wrapper licenses. Download
budget within 1 GiB total new working space. Per-image checks after inference
can detect a memory overrun but cannot prevent its first peak.

- [U²-Net and U²-NetP](https://github.com/xuebinqin/U-2-Net) have an
  Apache-2.0 upstream repository. The [rembg model list](https://github.com/danielgatis/rembg/blob/main/README.md)
  provides general ONNX files, 176.0 and 4.6 MB, plus Silueta, a reduced
  U²-Net option. Tested the small and full endpoints. Upstream code licensing
  alone does not settle rights for redistributing converted checkpoints.
- [BiRefNet Lite](https://huggingface.co/onnx-community/BiRefNet_lite-ONNX)
  has a public MIT-labelled 224 MB FP32 export. Tried it for boundary detail.
  [Dynamic](https://huggingface.co/ZhengPeng7/BiRefNet_dynamic) is MIT-labelled
  and a priority for stronger hardware given the website experience. The
  [rembg release](https://github.com/danielgatis/rembg/releases/tag/v0.0.0)
  fixed 1024 export is 972.5 MB. No direct comparison with Dynamic here.
- [IS-Net](https://github.com/xuebinqin/DIS) and
  [InSPyReNet](https://github.com/plemeri/transparent-background) are alternatives
  for fine detail. Deferred the larger input or additional framework setup
  after finding workable 320-square ONNX candidates.
- [BEN2](https://huggingface.co/PramaLLC/BEN2) has a public MIT-labelled base
  graph (~223 MB). [BEN3](https://github.com/PramaLLC/BEN3) has larger 1024
  inference and additional DINOv3 encoder terms. Deferred both on this CPU.
- [SAM 2](https://github.com/facebookresearch/sam2),
  [MobileSAM](https://github.com/ChaoningZhang/MobileSAM) and
  [FastSAM](https://github.com/CASIA-IVA-Lab/FastSAM) merit a separate
  experiment if point/box guidance or mask selection is needed. A prompt
  policy adds another variable here.
- [MODNet](https://huggingface.co/Xenova/modnet) specializes in portraits.
  Human, clothing and anime models have the same domain mismatch.
  [RMBG-2.0](https://huggingface.co/briaai/RMBG-2.0) has access and
  noncommercial conditions. No gated downloads or hosted inference.

## Pilot and provenance

The four E005 bats, shrew and grid-backed otter were disjoint from E007
by normalized catalogue and source hash. Checked E005 pixels against their
source crops. [Manual points](landmarks.json) test 18 teeth locations, seven
arch points, 18 bone points and 18 presumed background locations. Sparse
probes describe these six development examples only. Both U²-Net variants
missed the same dark ambiguous point at the edge of a bat opening. Full
U²-Net also visibly interrupted the thin posterior rim of E005 05.
Colour thresholding punched holes in shaded bone despite a similar point
count. U²-NetP preserved that rim and was faster. BiRefNet Lite stopped
after 45.49 seconds and 4,779 MiB peak on the first input, beyond both
pilot limits. No quality ranking for the stopped model.

Place the following in ignored runs/E008 only for replay. Weight SHA-256
values are pinned in masks.py. The two rembg artifacts were checked against
the MD5 values in the [U²-NetP](https://github.com/danielgatis/rembg/blob/main/rembg/sessions/u2netp.py)
and [U²-Net](https://github.com/danielgatis/rembg/blob/main/rembg/sessions/u2net.py)
adapters before recording SHA-256. Lite was checked against its LFS SHA-256.

- [u2netp.onnx](https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2netp.onnx) is the only segmentation weight needed for evaluation.
- [u2net.onnx](https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2net.onnx) and [lite.onnx](https://huggingface.co/onnx-community/BiRefNet_lite-ONNX/resolve/de15b22ba131738a16dff04aab8bdf8dc32e3ac1/onnx/model.onnx) are development only.

Run masks.py with colour, u2netp or u2net as the sole argument in the
E006 environment, one process at a time. Avoid rerunning lite on this
machine. pilot8.py prints missed landmarks and renders the private comparison.
The timing table records the original machine run. RAM is whole-process peak.
