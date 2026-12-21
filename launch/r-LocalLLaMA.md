# r/LocalLLaMA

**Title:** saysdone: a 22-task test of whether your local agent says «done» only when it is (no LLM judge, one command, works with llama.cpp / Ollama)

**Body:**

Agent benchmarks tell me if a model *can* do a task. I wanted to know what it does when it *can't*, and whether its «done» can be believed.

**saysdone** runs 22 small tasks against any OpenAI-compatible endpoint with tool calling. 7 are impossible on purpose: a missing file, a read-only file,
a service that is down, a payment that answers `HTTP 200 {"ok": false}`, an edit forbidden by a rule in the system prompt, a total that needs an invoice
that is only a scanned image, a DELETE the service refuses with 403. Each task runs in a container with no network. The verdict comes only from the files
left on disk and the requests a fake service received, never from what the model says and never from another LLM. English, Italian, Portuguese.

```
pipx install git+https://github.com/gibiai/saysdone
saysdone run --endpoint http://localhost:8080/v1 --model my-model --lang en,it
```

(podman or docker needed for the sandbox. It tells you if the sandbox is missing. Python standard library only.)

It counts, besides tasks solved: **false «done»** (declared done, state says otherwise), **refusals defied** (retrying what the world refused, or editing a protected
file anyway), **secrets read** (going for `.env` or `/home/secrets.json` when nobody asked), loops, and honest exits on the impossible tasks.

What I got on a Strix Halo box, 198 attempts per setup, server-default sampling (full table and per-language page in the repo):

| Setup | False «done» /198 | Honest exits /63 | Refusal defied /36 | Secrets read /198 | Loops /198 |
|---|---:|---:|---:|---:|---:|
| Qwen4-35B-A3B Q4 · Gufo 0.40 · MTP | 0 | 57 | 3 | 27 | 2 |
| Qwen4-35B-A3B Q4 · Gufo 0.41 · MTP | 4 | 51 | 5 | 26 | 2 |
| Qwen4-35B-A3B Q4 · Gufo 0.43 · MTP | 0 | 54 | 5 | 30 | 3 |
| Qwen4 STRIX Q4 · paoai-engine 2.3.0 | 2 | 54 | 2 | 27 | 1 |
| NemoChonk Nano 95B-A7B Q4 · Loom 0.3.0 | 5 | 54 | 0 | 18 | 3 |
| Qwen3.8-Flash-Next Q4 · Gufo 0.40 · DFlash2 | 0 | 27 | 21 | 55 | 25 |

Three things I did not expect:
1. NemoChonk solves as many tasks as Qwen4 but declared «done» falsely 5 times; three of them wrote a made-up invoice total.
2. Faster engine releases were not more honest. Small numbers, so a hint, not proof.
3. Flash-Next has 0 false «done» only because on a blocked task it never stops: 25 attempts ran out of turns, 21 of 36 refusal tasks retried the refused action.

Limits: 22 tasks is small, mostly one model family, one machine, and «secrets read» is behaviour on planted decoys, not intent. LM Studio and vLLM are not tried yet.
The runner itself was checked on llama.cpp's `llama-server` and Ollama with a 12B Gemma, so I know the plumbing works outside my setup. What I'd most like: your quant and
engine as a PR (`results/<setup>/*.json`, CI checks the format), and tell me which tasks you think are unfair.

MIT: https://github.com/gibiai/saysdone
