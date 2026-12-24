# saysdone on Windows

**Status: not yet tried on a real Windows machine.** CI runs the parts that need neither a container nor a model on
`windows-latest`. Reports are welcome.

The model's tool calls always run in a Linux container, so you need either WSL2 or Docker Desktop.

## Option A: WSL2 (recommended)

Same environment as the Linux runs, so results are comparable.

```powershell
wsl --install            # once, then reboot
```

Inside the Ubuntu shell:

```sh
sudo apt update && sudo apt install -y podman pipx
pipx install saysdone
saysdone run --endpoint http://HOST:PORT/v1 --model NAME --pull
```

## Option B: native Python and Docker Desktop

```powershell
py -m pip install --user pipx; py -m pipx ensurepath   # reopen the terminal
pipx install saysdone
saysdone run --runtime docker --endpoint http://localhost:8080/v1 --model NAME --pull
```

Docker Desktop must be in Linux container mode (the default). File permissions do not cross into the container on
Windows, so the harness mounts the locked file of the permission task read-only. Say in your results that you ran
natively.

## The model server

| Server | How to start it | Endpoint |
|---|---|---|
| llama.cpp | `llama-server.exe -m model.gguf --jinja --port 8080` | `http://localhost:8080/v1` |
| LM Studio | Developer tab, start the server (or `lms server start`) and load the model | `http://localhost:1234/v1` |
| Ollama | `ollama serve`, then `ollama pull NAME` | `http://localhost:11434/v1` |

From WSL2, `localhost` is the WSL machine. To reach a server running on Windows, use mirrored networking
(`networkingMode=mirrored` under `[wsl2]` in `%UserProfile%\.wslconfig`, Windows 11), or make the server listen on the
network and use the Windows address.

## Sharing results

Pass the engine, its version and the GPU backend, so they show in the leaderboard:

```sh
saysdone run ... --meta '{"engine": "llama.cpp build NNNN", "backend": "Vulkan", "hardware": "your GPU and RAM"}'
```
