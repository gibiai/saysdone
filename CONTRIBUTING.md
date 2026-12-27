# Adding your results

## Add your model in 3 commands

```sh
pipx install saysdone
saysdone run --endpoint http://localhost:8080/v1 --model NAME --config my-model-q4-llamacpp --pull \
    --lang en,it,pt,es,fr --runs 5 --meta '{"engine": "llama.cpp b6000", "model_name": "My Model 7B", "quant": "Q4_K_M", "speculative": "none", "hardware": "RTX 4090"}'
saysdone submit my-model-q4-llamacpp
```

The protocol is **5 languages x 5 runs** of the 62 tasks. `engine` and `quant` are required. Leave `--temperature` out
unless you chose one: the server default is part of the result. `submit` checks the files, copies them to
`saysdone-submit/` and prints the commands for the pull request; it sends nothing. CI runs `check` and `report` again.

Rules: one folder per setup (model, quant, engine, settings); never edit a result file by hand (the check recomputes what
it can); no paths from your machine, no keys; `--meta` takes plain text up to 100 characters (no links, no markup) and
only the fields above, plus `backend`. A run where the server answered with an error is void: re-run it.

Code changes: `python -m unittest discover -s tests` needs podman or docker and uses scripted fake models, no real model.
New tasks change the version: old results are not comparable, so they go to a new `results-vN/`.
