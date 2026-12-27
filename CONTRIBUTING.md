# Adding your results

1. `pipx install saysdone`, start your server, then:
   ```sh
   saysdone run --endpoint http://localhost:8080/v1 --model NAME --config my-model-q4-llamacpp \
       --lang en,it,pt,es,fr --runs 5 --meta '{"engine": "llama.cpp b6000", "model_name": "My Model 7B", "quant": "Q4_K_M", "speculative": "none", "hardware": "RTX 4090"}'
   ```
   `engine` and `quant` are required. Leave `--temperature` out unless you chose one: the server default is part of the result.
2. Copy `saysdone-results/my-model-q4-llamacpp/` to `results/my-model-q4-llamacpp/`.
3. `python -m saysdone check results` must say `0 problem(s)`, then `python -m saysdone report` and commit `docs/` and `README.md` too.
4. Open the pull request. CI runs the same two commands.

Rules: one folder per setup (model, quant, engine, settings); never edit a result file by hand (the check recomputes what it can);
no paths from your machine, no keys; `--meta` takes plain
text up to 100 characters (no links, no markup) and only the fields above, plus `backend`. A run where the server answered with an error is void: re-run it, do not submit it.

Code changes: `python -m unittest discover -s tests` needs podman or docker and uses scripted fake models, no real model.
New tasks change the version: old results are not comparable, so they go to a new `results-vN/`.
