# Conventions for TeamTomo plugin skills

Rules every skill in `plugins/` follows. See `DESIGN.md` for why.

## Layout

```
plugins/<plugin>/
  .claude-plugin/plugin.json
  skills/<skill>/
    SKILL.md            # < 500 lines
    scripts/            # glue scripts, each with --help
    references/         # longer material, loaded on demand
  tests/                # pytest tests for the scripts
  evals/<skill>-<case>/ # claude plugin eval cases
```

- `name` in the frontmatter equals the skill's folder name.
- Put the `description` in double quotes: an unquoted description containing `: `
  is invalid YAML.
- A skill that is not ready sets `disable-model-invocation: true`, so Claude never
  picks it up on its own.

## SKILL.md

Sections, in this order:

1. **Purpose**: one paragraph.
2. **Setup check**: load the config, check that the packages or apps the skill needs
   are installed (the `setup` skill's `check_env.py` reports this), and say what to do
   when something is missing. A missing tool stops the skill cleanly; it never falls
   back to a different tool without asking.
3. **Inputs / outputs**: a table of every file the skill reads or writes, its path
   pattern, and which skill produces or uses it. This is how skills hand work to each
   other.
4. **Procedure**: numbered steps, with the decision points where the user is asked.
5. **General rules**: the hard-won lessons.
6. **References**: what is in `references/` and when to read it.

- The `description` is written generically and lists the phrases that should trigger
  the skill.
- Refer to other skills by bare name (`conventions`), never by path or
  `<plugin>:` prefix.
- Script paths are written as `${CLAUDE_SKILL_DIR}/scripts/<script>`.

## Config, workstation and HPC

- Site and user values come from `~/.config/teamtomo/config.toml` (or
  `$TEAMTOMO_PLUGINS_CONFIG`), written by the `setup` skill. Never write a path,
  partition, account, node name or GPU type into a skill.
- Every job script runs under `sbatch` and as plain `bash`. It does not rely on
  `SLURM_*` variables without a fallback (`${SLURM_CPUS_PER_TASK:-$(nproc)}`).
- `#SBATCH` lines carry only site-neutral options (job name, output, CPUs, memory,
  time). Partition, account and GPU requests are added at submission from the config.
- Exit codes are honest: a failed step fails the job.
- Microscope parameters come from the data (or a flag), never a literal in a script.
  Fluence on the sample is the exception: ask the user, because recorded dose and
  counts are measured at the detector.

## Scripts

- Scripts are glue between files and TeamTomo packages or apps. When a script grows
  real logic, move that logic into a package or app and call it.
- Every script has `--help`. Script files are never named `test_*`, so pytest does not
  collect them.
- Scripts run with the Python environment recorded by `setup`. Stdlib-only helpers that
  must run before that environment exists (like `check_env.py`) stay stdlib-only.
- Shared helpers live in one place in the core plugin and are symlinked into other
  plugins. Never use `../` paths that leave the plugin folder.

## QC output and provenance

- Each step writes `<output>/qc/<step>.png` and `<output>/qc/<step>.json`. The SKILL.md
  says what a good result looks like in each, and Claude reads both before going on.
- Each unit of work (a movie, a series) writes a `run.json` with the merged config,
  package versions, device, timings, results and status, as teamtomo-workflows does.
  A re-run skips units whose `run.json` says finished; failures are logged and the run
  carries on.

## Knowledge

- Write lessons as general rules with the symptom and the check: "if X, you will see
  Y; check with Z".
- Worked examples use public datasets only, described by what they are, with few result
  numbers.
- Name file formats (MRC, STAR, mdoc), not other processing programs.
- Defaults derived from a few datasets are fallbacks: skills refit or read parameters
  for each new dataset.

## Tests and evals

- Script tests in `plugins/<plugin>/tests/` run in the normal pytest CI. They must not
  need GPUs, cluster access or large data.
- Each skill gets 3-5 eval cases in `plugins/<plugin>/evals/<skill>-<case>/`: a
  realistic `prompt.md`, a `skill-fired` grader, and `llm` graders that each judge one
  behaviour. Include one case where the needed packages are not installed. Evals must
  not need data or submit jobs.
- Before a PR: `claude plugin validate . --strict`, pre-commit, and the plugin's tests.

## Versions

Do not set `version` in `plugin.json` by hand. The coordinated release sets it.
