---
name: tilt-series-to-tomogram
description: "Turn tilt series into tomograms with TeamTomo by driving teamtomo-workflows: reconstruct from an existing per-series alignment, or align from scratch (cross-correlation, tilt-axis refinement, projection matching, per-tilt CTF) and reconstruct, plus a fiducial-tracking arm with TeamTomo packages when gold is present. Runs on a GPU workstation or Slurm cluster. Use when the user wants to align tilt series, refine a tilt axis, track gold fiducials, reconstruct tomograms, or run teamtomo-workflows."
# draft: keep Claude from picking this skill up on its own until it is tested
disable-model-invocation: true
---

# Tilt series to tomogram

> **Draft.** Not yet tested as a skill. Lessons come from processing EMPIAR-10499 with
> TeamTomo (`references/worked-example-empiar-10499.md`).

Drives [teamtomo-workflows](https://github.com/jtcarrion/teamtomo-workflows), which
runs TeamTomo packages for two routes, from a config file, with resume and per-series
provenance:

- **`xml_to_tomograms`**: reconstruct from an alignment that already exists as one XML
  per series in a project folder (its configs call this `warp_project`).
- **`tsa_to_tomograms`**: align from scratch (tiltxcorr, tilt-axis refinement,
  projection matching at twice the alignment pixel size), estimate one defocus per tilt,
  and reconstruct. Takes a project folder, or plain stacks (`<name>.st` with
  `<name>.rawtlt` or `.tlt`).

For what it does not do, this skill uses TeamTomo packages directly: the fiducial
arm (torch-tsa-fiducial-tracking, torch-tsa-fit-to-tracks), and the defocus gradient
and hand from `ctf-estimation`.

## Setup check

1. Run the `setup` skill's `check_env.py` with the environment from the config.
2. Read `[apps] teamtomo_workflows` (the checkout) and `teamtomo_workflows_python` (its
   environment) from the config. If they are empty, offer to install it as its README
   says (uv venv, CUDA PyTorch for the driver, then `requirements.txt`); ask where
   first, and never install without asking.
3. teamtomo-workflows pins TeamTomo to specific commits (plus a fork of
   torch-tilt-series until teamtomo#159 is merged). Run it only in its own environment.
   Its pin predates the torch-ctf sign flip (see `conventions`), so do not upgrade
   torch-ctf in that environment.

## Inputs / outputs

| artifact | path pattern | produced / consumed | by |
|---|---|---|---|
| tilt averages | `movies-to-micrographs` output | consumed | `movies-to-micrographs` |
| CTF per tilt (with gradient) | `ctf-estimation` output | consumed | `ctf-estimation` |
| metadata | `<data>/<series>.mdoc` | consumed | user |
| stacks and angle files (plain-stack route) | `<work>/stacks/<series>.st`, `<series>.rawtlt` | produced | this skill |
| run config | `<work>/<workflow>_<tag>.yaml` | produced | this skill |
| tomogram | `<root>/<series>/<series>_<pixel size>Apx.mrc` | produced (teamtomo-workflows) | user (viewing, picking) |
| per-series record | `<root>/<series>/run.json` (merged config, package versions, GPU, timings, results, status) | produced (teamtomo-workflows) | this skill (QC, resume) |
| alignment | `<root>/<series>/alignment.json` (TeamTomo `TiltSeries`, Å) and `<series>.xml` | produced (teamtomo-workflows) | fiducial arm, other programs |
| per-tilt defocus | `<root>/<series>/ctf.json` | produced (teamtomo-workflows) | QC |
| run summary | `<root>/batch_summary.csv`, `<root>/logs/` | produced (teamtomo-workflows) | this skill |

## Choose the route

| the user has | route |
|---|---|
| an alignment per series as XML in a project folder | `xml_to_tomograms` |
| a project folder without a usable alignment | `tsa_to_tomograms` with `input.warp_project` |
| per-tilt averages from `movies-to-micrographs` | build stacks and angle files in mdoc order (step 1), then `tsa_to_tomograms` with `input.stacks` |
| gold beads and a need for the best alignment | `tsa_to_tomograms`, then the fiducial arm (step 5) |

## Procedure

1. **Assemble** (plain-stack route). Take tilt membership, order and angles from the
   mdoc, not from file names; ignore movies the mdoc does not list. Write one `.st` per
   series in tilt-angle order with its `.rawtlt`. Cumulative dose per tilt is the
   acquisition position times the fluence per tilt, which the user gives (the mdoc dose
   is detector counts; see `movies-to-micrographs`). The plain-stack route skips CTF
   and dose weighting in reconstruction because it has neither; say so to the user.
2. **Config.** Copy the matching file from the checkout's `configs/` and set:
   - input paths, `output.root`, `compute.device`;
   - `alignment.axis_prior`: the mdoc's per-image rotation angle rather than a blind
     search (see General rules on the 90° trap);
   - `alignment.flip_hand`: from `ctf-estimation`'s defocus-gradient hand check, not a
     guess (teamtomo-workflows cannot decide the hand from images);
   - `ctf.fit_range_angstrom`, `ctf.defocus_range_um`: bracket the data, as in
     `ctf-estimation`;
   - `reconstruction.pixel_spacing`, `reconstruction.thickness_angstrom` (leave null
     to use the project's value or 1.5 × the detected slab).
3. **Run one series first**:
   `<teamtomo_workflows_python> <checkout>/batch.py --config <config> --series <one>`.
   Check its QC (step 6) with the user, then run all series. `batch.py` runs series one
   after another on one GPU, skips finished ones and logs failures. To use several GPUs
   or Slurm jobs, split the series list across runs with `--series` and `--device`, all
   writing to the same `output.root`.
4. **Resume** by running the same command again; use `--overwrite` only to redo a
   series on purpose.
5. **Fiducial arm** (gold present). Load `alignment.json` as the starting
   `TiltSeries`, then `track_fiducials` (bead diameter in Å) and `fit_tilt_series`,
   and reconstruct from the refined `TiltSeries` with `reconstruct_tomogram`
   (teamtomo-workflows' `tsa.py: reconstruct()` shows the call and conventions). Write
   its own `run.json` alongside. <!-- TODO: propose this arm upstream in teamtomo-workflows. -->
6. **QC.**
   - `run.json`: status, timings and results per series; `batch_summary.csv`: tilt axis
     and thickness per series. Fold axis angles into one 180° window before comparing,
     and flag series far from the dataset median.
   - `ctf.json`: apply `ctf-estimation`'s rules (defocus at a search bound, jumps
     between neighbouring tilts).
   - Central xy and xz slices of each tomogram; a hand check (below).

## General rules

- The tilt axis is only defined modulo 180°, and axis + 180° gives the mirror-image
  tomogram. Averaging fits from both sides of the wrap gives nonsense (175.5° and −4.3°
  average to about 85°); fold first.
- An mdoc header's tilt-axis angle can be rotated 90° from the raw frames when the
  acquisition software saved rotated images. Start from the per-image rotation angle
  and confirm by refinement.
- teamtomo-workflows fits one defocus per tilt, with no gradient across the image; use
  `ctf-estimation`'s linear model for the gradient and the hand.
- Sample-tilt estimation during cross-correlation can return large, wrong values and
  degrade shifts; treat it as a diagnostic and cross-check against the defocus
  gradient.
- Projection matching against all other tilts drifts; against lower tilts it converges
  in a few sweeps. A slab much thicker than the specimen drifts and a thinner one
  biases the result.
- On EMPIAR-10499, gold tracking beat projection matching by about four times in
  per-tilt shift error; prefer the fiducial arm when beads are present.
- Template-based bead detection beat the CNN segmenter (torch-segment-fiducials-2d) at
  high tilt, where touching beads merge.
- Hand check: correlate the tomogram (band-passed, e.g. 100–30 Å) against a reference
  in its original orientation and flipped in z, x and y; the original should win
  clearly.
- When converting alignments to or from another program's files, fit that program's
  own tracks first: a correct conversion reproduces its residuals.

## References

- `references/worked-example-empiar-10499.md`: settings and outcomes on a public
  dataset.
- teamtomo-workflows' README and `configs/`: every option, with defaults in
  `teamtomo_workflows/config.py`.
