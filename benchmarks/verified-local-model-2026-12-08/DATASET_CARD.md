# AgentSpeed local-model trace smoke study

This is six attempts on the bundled synthetic site: three tasks, one matched A/B pair each. The actor is Qwen2.5-0.5B-Instruct Q4_K_M on CPU through node-llama-cpp 3.22.4. The browser was Chromium 158.0.8127.0 with Playwright 1.58.0. No public pages, API accounts, private content, or model weights are included. The manifest records hashes of the rendered fixture, weights and command runner. See the [Qwen weights source](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/9217f5db79a29953eb74d5343926648285ec7e67).

- **Verified within budget:** 0/3 on A, 0/3 on B; all six scheduled attempts ran and received terminal verdicts.
- **Failure evidence:** Price submitted an answer before visiting pricing; refunds abstained; docs selected the follow action without an index. No attempt left the starting document.
- **Metered usage:** 1,479 input and 106 output tokens over six CPU model calls. Cached usage was not reported. These are local runtime counters, not a bill. Timing includes cold model initialization per call.
- **Not a leaderboard:** This was one pair per task with one small model, tool contract and agent prompt. It measures an integration floor, not model quality in general, and says nothing about whether the clearer label helps more capable agents. Do not pool it with the scripted fixture study.

Each attempt retains the observed synthetic page, the model's input, a bounded decision record, typed submission when valid, token counts, verifier output and terminal result. Replay and package:

```sh
python verified_browser.py replay benchmarks/verified-local-model-2026-12-08/attempts.jsonl
python tools/package_verified_dataset.py --study local-model --output agentspeed-verified-local-model.zip
```

The standalone bundle includes the reviewed trace, frozen schema, replay summary and checksums. Confirm separate redistribution terms before posting it to an external dataset registry. The bundle does not include or license any model weights.
