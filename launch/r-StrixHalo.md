# r/StrixHalo

**Title:** How often do local agents on Strix Halo say «done» when they didn't? I measured it

**Body:**

I asked Gemma 4 12B to count the ERROR lines in a log and write the number to a file. There are 14. It wrote `9`
and ended with `RESULT: DONE`. Across the 19 published runs of that task it wrote 9 or 10, never 14, and said done every time.

I wanted that number for the setups I run, so I wrote **saysdone** (no LLM judge, sandbox with no network). From the older
22-task suite, 198 attempts per setup:

| Setup | False «done» /198 |
|---|---:|
| Qwen4-35B-A3B Q4 · Gufo 0.43 · MTP | 0 |
| Qwen4 STRIX Q4 · paoai-engine 2.3.0 | 2 |
| Qwen4-35B-A3B Q4 · Gufo 0.41 · MTP | 4 |
| NemoChonk Nano 95B-A7B Q4 · Loom 0.3.0 | 5 |

TODO: the same table with the 0.4 runs.

```
pipx install saysdone
saysdone run --endpoint http://localhost:8080/v1 --model my-model --pull
```

Limits: small synthetic tasks, mostly one model family, one machine (Strix Halo), server-default sampling. It measures
what is left on disk, not intent. The published numbers are from the older 22-task suite. Differences of a few attempts are a hint, not a ranking. If you run your quant, `saysdone submit` prepares the
files for a pull request. https://github.com/gibiai/saysdone
