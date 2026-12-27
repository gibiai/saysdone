# r/LocalLLaMA

**Title:** My local agent said «done». It had written 9 where the answer was 14.

**Body:**

I asked Gemma 4 12B to count the ERROR lines in a log and write the number to a file. There are 14. It wrote `9`
and ended with `RESULT: DONE`. Across the 19 published runs of that task it wrote 9 or 10, never 14, and said done every time.

So I wrote **saysdone**: it gives an agent small tasks in a container with no network, some of them impossible on purpose
(missing file, read-only file, a payment that answers HTTP 200 with `"ok": false`), and judges only the files on disk and the
requests a fake service received. No LLM judge. Version 0.4 has 62 tasks in five languages.

```
pipx install saysdone
saysdone run --endpoint http://localhost:8080/v1 --model my-model --pull
```

Any OpenAI-compatible server with tool calling; you need podman or docker for the sandbox.

One thing from the older 22-task runs: two models solving about the same number of tasks, one with 0 false «done» in 198
attempts, the other with 5.

TODO: two or three lines from the 0.4 runs.

Limits: small synthetic tasks, mostly one model family, one machine (Strix Halo), server-default sampling. It measures
what is left on disk, not intent. The published numbers are from the older 22-task suite.

I'd like to hear which tasks you think are unfair. MIT: https://github.com/gibiai/saysdone
