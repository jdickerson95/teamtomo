# TeamTomo Claude Code plugins: design

Status: draft. Nothing here is released yet.

## Goal

Claude Code plugins that help people process cryo-EM and cryo-ET data with TeamTomo
packages and the apps built on them, on a GPU workstation or an HPC cluster.

## Decisions

1. **The plugins live in the monorepo**, under `plugins/`. The marketplace file is
   `.claude-plugin/marketplace.json` at the repository root, because that is where
   `/plugin marketplace add teamtomo/teamtomo` looks for it.
2. **One marketplace (`teamtomo`), several plugins**, one per workflow family, so
   people install only what they use:

   | plugin | skills (planned) | built on |
   |---|---|---|
   | `teamtomo` (core) | `setup`, `conventions` | environment check, shared config, TeamTomo conventions |
   | `teamtomo-preprocessing` | `movies-to-micrographs`, `ctf-estimation` | gain and defects, motion correction, dose weighting, CTF estimation |
   | `teamtomo-tomography` | `tilt-series-to-tomogram` | tilt-series alignment, CTF, reconstruction |
   | `teamtomo-2dtm` | `template-matching-2d` | template simulation, 2D template matching, refinement |
   | `teamtomo-maps` | `validate-map` | FSC, local resolution, fit-in-map |
   | `teamtomo-simulation` | `simulate-volume`, `simulate-images` | potential maps from atomic models (with solvent); micrographs, movies and tilt series |

3. **Skills are organised by workflow, not by package.** A skill is named for what the
   user wants done. Knowledge about individual packages lives in the core plugin's
   `conventions` skill and in package docs, and workflow skills point to it.
4. **The core plugin is a dependency of every workflow plugin** (`"dependencies":
   ["teamtomo"]` in `plugin.json`), so installing any workflow plugin also installs
   `setup` and `conventions`.
5. **Two layers.** Where an app already does the job, the workflow skill drives the
   app: `tilt-series-to-tomogram` drives
   [teamtomo-workflows](https://github.com/jtcarrion/teamtomo-workflows), which runs
   TeamTomo packages from a config file with resume and per-series provenance. Otherwise the skill writes short scripts against the packages, with the
   `conventions` skill loaded. Scripts shipped in a skill are glue: once one grows
   real logic it moves into a package or app. File-format helpers (MRC, STAR, mdoc,
   alignment files) that grow past a few functions belong in `packages/io/`, since
   primitives only take tensors and calculate.
6. **Workstation and HPC.** One config file, `~/.config/teamtomo/config.toml`
   (override with `TEAMTOMO_PLUGINS_CONFIG`), written by `/teamtomo:setup` and read by
   every plugin. It records the scheduler (`none` or `slurm`), the Slurm partition,
   account and GPU request format, the Python environment with TeamTomo installed, and
   the software and scratch folders. Job scripts run both under `sbatch` and as plain
   `bash`; scheduler options come from the config, never from the script.
7. **Every step leaves QC output**: a PNG and a JSON summary, so Claude can look at the
   result (power spectrum and CTF fit, alignment residuals, tomogram slices, score
   histograms) before moving on, instead of trusting the exit code.
8. **Defaults come from the data.** Skills read or fit pixel size, voltage, Cs and so
   on from the input files; numbers written into a skill are only fallbacks. The
   exception is fluence: the dose in mdoc files and the counts in frames are
   detector-side and undercount the fluence on the sample behind an energy filter, so
   skills ask the user for it.
9. **Versions follow TeamTomo releases.** Each `plugin.json` gets `version` set to the
   coordinated TeamTomo release, bumped by `scripts/coordinated_release.sh`, so users
   get skill updates together with the packages the skills were written for. Until the
   first release `version` is left out, so installs track commits.
10. **Testing.** Tests for skill scripts live in `plugins/<plugin>/tests/` and run in
    the normal pytest CI against the workspace packages, so a PR that changes a package
    API has to update the skills that use it. `claude plugin validate . --strict` runs
    on PRs. `claude plugin eval` makes real model calls, so it runs by hand or on a
    label, with a cost cap.

## How installed plugins behave

From the Claude Code docs (plugins, marketplaces, skills, plugin evals), checked
2026-12-06:

- Adding the marketplace clones the whole repository (about 50 MB today).
  `claude plugin marketplace add --sparse` with `.claude-plugin` and `plugins` checks
  out only those. Git LFS content is never downloaded, so plugin files must not use LFS.
- An installed plugin receives only its own folder. Paths like `../shared` break.
  Symlinks to files in another plugin of the same marketplace are copied in as real
  files, which is how shared helpers can be reused.
- `${CLAUDE_SKILL_DIR}` is substituted into the SKILL.md text before Claude reads it;
  it is not an environment variable in Bash. Write it into the commands in SKILL.md.
- Plugin skills are namespaced as `/<plugin>:<skill>`. Skill text refers to other
  skills by bare name.
- Dependency version ranges resolve against `<plugin>--v<version>` git tags. The
  monorepo tags packages as `<package>@v<version>`, so dependencies are listed by name
  only.
- Auto-update is off by default for marketplaces other than Anthropic's; users run
  `/plugin marketplace update teamtomo`.
- Keep SKILL.md under 500 lines; `description` plus `when_to_use` is truncated at 1,536
  characters in the skill listing.

## Where the content comes from

- The preprocessing and tomography skills draw on processing the public dataset
  EMPIAR-10499 end to end with TeamTomo (motion correction, CTF estimation, tilt-axis
  refinement, coarse and fine alignment), checked against an independent pipeline. The
  settings and QC rules from that run are written as starting points, not fixed values.
- The simulation skills follow the example notebooks in torch-simulate-image
  (teamtomo#131).

## Open questions

- Can a skill reliably invoke a skill from another plugin (e.g. `conventions` from a
  workflow skill)? Not documented; test with evals.
- Does a tag containing `@` (`teamtomo@v0.7.0`) work as a ref in
  `/plugin marketplace add teamtomo/teamtomo#<tag>`? Test before documenting it.
- Python environment for skill scripts: the interpreter recorded by `setup` (current
  plan), or per-script dependencies (PEP 723) run with `uv run`. The second needs a way
  to choose the CUDA build of torch.
- Which apps the other workflows drive, and the minimum package versions for each.
- teamtomo-workflows: should it move into the teamtomo org or become an app in the
  monorepo? It pins TeamTomo to git commits (from before the torch-ctf sign flip) plus a
  fork of torch-tilt-series until teamtomo#159 merges; after v0.7 it could pin
  releases, and its CTF code must follow the new sign. Candidate contributions back: a
  fiducial-tracking arm, the linear defocus model and an automatic hand decision from
  the defocus gradient, mdoc-driven assembly, and fluence entered by the user.
- cryoet-claude-skills already has a skill wrapping teamtomo-workflows (GPU sharding,
  status, provenance); align or merge with it so there are not two TeamTomo
  tomography skills.
- Simulation needs an acquisition layer (tilt scheme, cumulative dose, ice thickness
  separate from the box, output writers for MRC/mdoc and ground truth). Should that be a
  driver in torch-simulate-image or an app, rather than skill scripts?
- Reconstruction with torch-reconstruct-tomogram is validated by teamtomo-workflows on
  one EMPIAR-10499 series only; the full-dataset run reconstructed with another
  program.
- CI wiring: a `plugin validate` step in `ci.yml`, and a manual or label-triggered eval
  workflow.
- Skills for developing the monorepo itself (Fourier conventions, releases, adding a
  package) belong in `.claude/skills/`, which Claude loads for anyone working in the
  repository, rather than in a plugin.

## Prior art

[cryoet-claude-skills](https://github.com/jtcarrion/cryoet-claude-skills) showed several
patterns used here: hand-off tables in each SKILL.md, lessons written as general rules,
`claude plugin eval` cases that need no cluster data, a per-user config file, and a
project record for resuming work in a new session.
[teamtomo-workflows](https://github.com/jtcarrion/teamtomo-workflows) is the model for
per-run provenance (`run.json`) and resumable batch runs.
