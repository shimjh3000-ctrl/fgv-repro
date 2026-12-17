# Open-Weight Confirmation Run — GSM8K, C0/C3/C5

Post-hoc confirmatory measurement supporting Papers A/B
("Failure-Guided Verification Rules ..." / "Occurrence-Level Raw-Response Preservation ...").

- Model: Qwen/Qwen2.5-1.5B-Instruct (GGUF q4_k_m), fully open weights
- Runtime: llama.cpp (CPU-only, no GPU required)
- Task: GSM8K test set, first 240 problems
- Conditions: C0 (single response) / C3 (retry on missing final answer) / C5 (pre-check + verification + retry)
- Sampling: temperature 0.7 with per-call seeds (resampling enabled, unlike the earlier greedy smoke test)
- Status: post-hoc confirmation report; not part of the preregistered rounds

## One-click reproduction

1. GitHub Actions → "Open-weight confirmation run (CPU)" → Run workflow.
   Runs on free CPU runners; no GPU or paid service required.
2. Or run locally:

```
pip install --user cmake
git clone --depth 1 https://github.com/ggml-org/llama.cpp lc
~/.local/bin/cmake -B lc/build -S lc -DGGML_NATIVE=OFF -DLLAMA_CURL=OFF
~/.local/bin/cmake --build lc/build -j
curl -sL -o qwen15b.gguf "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf"
lc/build/bin/llama-server -m qwen15b.gguf --host 127.0.0.1 --port 8031 -c 2048 &
python3 scripts/run_confirm.py
```

## Contents

- `scripts/run_confirm.py` — experiment runner (llama.cpp server, OpenAI-compatible endpoint)
- `experiments/gsm8k_ext/` — problem set, gold answers, prior GSM8K extension outputs
- `results/` — analysis outputs (FDR/effect sizes, detection Wilson CIs) and `confirm_arms.json` (this run)

## v1.0.1
- Trigger release for Zenodo GitHub archiving.
- Contents identical to v1.0.0 (open-weight confirmatory run, Qwen2.5-1.5B, GSM8K 240 items, C0/C3/C5).
