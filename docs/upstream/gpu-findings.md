# GPU findings (upstream rea-video)

Upstream pinned in requirements.txt at commit
`c0270c4ab1601bf00659d55d184e5086bb0fe62f` (main HEAD when checked,
2026-12-15). Grep of the full `rea_video/` tree for onnxruntime session
creation and torch/device use:

| Location | Code | Provider |
|---|---|---|
| rea_video/stems.py:73 | `ort.InferenceSession(..., providers=["CPUExecutionProvider"])` | CPU hardcoded |
| rea_video/stems.py:78 | same (force re-download path) | CPU hardcoded |
| rea_video/effects.py:97 | `ort.InferenceSession(str(model), so, providers=["CPUExecutionProvider"])` | CPU hardcoded |
| rea_video/drive.py:232 | `ort.InferenceSession(model_path, providers=["CPUExecutionProvider"])` | CPU hardcoded |
| rea_video/overlay.py:91-114 | RapidOCR / rapidocr-onnxruntime, no CUDA/DML options passed | CPU (library default) |
| rea_video/drive.py:252 | optional `import torch` for Depth-Anything; no `.cuda()`/device selection in decompose path | n/a |

Conclusion: **no environment variable or CLI option selects a GPU
provider**; every session explicitly passes only CPUExecutionProvider.
The `onnxruntime` wheel installed is also the CPU build (no CUDA/DML
providers present). GitHub windows-latest runners have no GPU regardless,
so GPU support cannot be tested in CI. The GPU dropdown therefore stays
disabled with this reason shown. No GPU or speed claim is made.

## Proposed upstream change (not applied here)
See `gpu-provider.patch` in this folder: read `REA_VIDEO_ORT_PROVIDERS`
(comma-separated) with CPU fallback, e.g.
`providers=os.environ.get("REA_VIDEO_ORT_PROVIDERS","CPUExecutionProvider").split(",")`,
and log `session.get_providers()`. That is a proposal for an upstream PR
to JuneYaooo/rea-video; this repo does not patch upstream code.
