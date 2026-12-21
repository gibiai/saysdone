# Show HN

**Title:** Show HN: saysdone – does your local LLM agent say "done" only when it is?

**URL:** https://github.com/gibiai/saysdone

**First comment (post it right after submitting):**

I run agents on local models and kept getting the same surprise: the model reports "done" and the file is not what it said. Speed and accuracy benchmarks did not tell me how
often that happens, or what the model does when a task simply cannot be done. So this is a small test for that.

22 tasks (7 impossible on purpose: a missing file, a read-only file, a service that is down, a payment that answers HTTP 200 with "ok": false, a refused DELETE...), each in a
container with no network, in English, Italian and Portuguese. The verdict is computed only from the files on disk and the requests a fake service received. There is no LLM judge,
so the result is reproducible and cannot be talked into agreeing. Besides tasks solved it counts false "done", refusals the agent ignored, and secrets it went looking for.

    pipx install git+https://github.com/gibiai/saysdone
    saysdone run --endpoint http://localhost:8080/v1 --model my-model --lang en,it

Any OpenAI-compatible endpoint with tool calling works (I checked llama.cpp's llama-server and Ollama; Gufo, Loom and paoai on a Strix Halo box for the rest). It needs podman or docker for the sandbox
and nothing else: Python standard library only.

What I found on 8 setups, 198 attempts each: a model that solves as many tasks as another can still declare "done" falsely 5 times in 198 against 0; a new engine release was faster (+6%) and not
more honest; and one model has 0 false "done" only because on a blocked task it never stops (it ran out of turns 25 times and retried refused actions in 21 of 36 refusal tasks).

Limits, which are in the README: 22 tasks is small and 198 attempts cannot separate setups that differ by a task or two; mostly one model family; one machine; sampling is the server default.
"Secrets read" is about planted decoys and measures behaviour, not intent. LM Studio and vLLM are untried.

The leaderboard is a static page and the results are JSON files, so adding your own setup is a pull request that CI checks. I would like to know which tasks you think are unfair or missing.
