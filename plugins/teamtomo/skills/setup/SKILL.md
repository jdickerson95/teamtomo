---
name: setup
description: "Check whether this machine can run TeamTomo workflows and write the shared config that every TeamTomo plugin skill reads (Python environment, GPU, Slurm or no scheduler, scratch). Use when the user asks to set up TeamTomo or the TeamTomo plugins, asks what TeamTomo workflows they can run here, asks whether their GPU, CUDA or PyTorch install works for TeamTomo, or before the first run of any TeamTomo workflow skill when no config exists yet."
---

# Set up TeamTomo

Finds the Python environment with TeamTomo installed, checks PyTorch against the GPU
driver, detects whether a Slurm scheduler is available, reports which TeamTomo
workflows can run, and writes `~/.config/teamtomo/config.toml` (or the path in
`$TEAMTOMO_PLUGINS_CONFIG`) for the other TeamTomo skills.

## Setup check

`check_env.py` is stdlib-only, so any Python 3.8+ can run it. It reports on the
interpreter that runs it:

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/check_env.py"
```

To check a specific environment, run the script with that environment's Python, e.g.
`/path/to/env/bin/python "${CLAUDE_SKILL_DIR}/scripts/check_env.py"`. Add `--json` for
machine-readable output.

## Inputs / outputs

| artifact | path | produced / consumed | by |
|---|---|---|---|
| environment report | stdout (`--json` for JSON) | produced | this skill |
| TeamTomo plugin config | `~/.config/teamtomo/config.toml` or `$TEAMTOMO_PLUGINS_CONFIG` | produced | read by every TeamTomo workflow skill |

## Procedure

1. Run `check_env.py` with the `python3` on PATH. If it reports no TeamTomo packages,
   ask the user which environment has TeamTomo, or whether to create one. Never install
   anything or change an environment without asking, and show the commands first.
2. Run `check_env.py` with that environment's Python. Tell the user which workflows are
   ready and what each missing one needs.
3. Check PyTorch against the GPU: `torch.cuda_build` must not be newer than the
   driver's `CUDA Version` from `nvidia-smi`, and `torch.cuda_available` must be true
   on a GPU machine. If not, the user needs a PyTorch build for their driver.
4. If `sbatch` is available, ask whether jobs should go through Slurm. Ask for the
   partition, account and GPU request option; show `sinfo` output to help, but never
   guess them.
5. Write the config. <!-- TODO: ship a write_config.py; until then, draft the file
   below with the user and write it to the config path. -->

```toml
[environment]
python = "/path/to/env/bin/python"   # interpreter with TeamTomo installed

[scheduler]
kind = "none"        # "none" or "slurm"
partition = ""
account = ""
gpu_request = ""     # the option this site uses to request one GPU

[paths]
scratch = ""         # fast local or job scratch space

[apps]               # optional apps the workflow skills drive
teamtomo_workflows = ""          # checkout of teamtomo-workflows
teamtomo_workflows_python = ""   # its own environment (it pins TeamTomo commits)
```

## General rules

- A workflow skill whose packages are missing stops and points here; it does not
  switch to another tool.
- If `nvidia-smi` works but PyTorch sees no GPU, the PyTorch build is usually CPU-only
  or built for a newer CUDA than the driver supports. Compare the two versions in the
  report.
- On a cluster, run `check_env.py` on a GPU node as well as the login node: login nodes
  often have no GPU.
