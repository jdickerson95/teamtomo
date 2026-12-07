---
name: tilt-series-to-tomogram
description: "Turn tilt series into tomograms with TeamTomo: tilt-series alignment (cross-correlation, fiducial tracking or projection matching), tilt-axis refinement, CTF estimation and reconstruction, on a GPU workstation or Slurm cluster. Use when the user wants to align tilt series, reconstruct tomograms, or run TeamTomo tilt-series alignment."
# not ready: keep Claude from picking this skill up on its own
disable-model-invocation: true
---

# Tilt series to tomogram

> **Planned.** This skill is an outline and is not ready for use.

Aligns tilt series and reconstructs tomograms with TeamTomo packages.

## Setup check

Run the `setup` skill's `check_env.py` with the environment from the config; this skill
needs the `tilt-series-to-tomogram` workflow to be ready. <!-- TODO: decide whether this
drives teamtomo-workflows or calls the packages directly. -->

## Inputs / outputs

| artifact | path pattern | produced / consumed | by |
|---|---|---|---|
| tilt images or stacks | `<data>/<series>.mrc` or `movies-to-micrographs` output | consumed | user or `movies-to-micrographs` |
| tilt angles and dose | mdoc or `.tlt` files | consumed | user |
| alignment | `<out>/<series>/alignment.json` | produced | this skill |
| tomogram | `<out>/<series>/<series>_<pixel size>Apx.mrc` | produced | user (viewing, picking) |
| QC | `<out>/<series>/qc/<step>.{png,json}` | produced | this skill |

## Procedure (outline)

1. Read tilt angles, dose order and pixel size from the metadata.
2. Coarse alignment by cross-correlation (torch-tiltxcorr).
3. Fine alignment: fiducial tracking and fitting (torch-tsa-fiducial-tracking,
   torch-tsa-fit-to-tracks) or projection matching (torch-tsa-projection-matching);
   tilt-axis refinement (torch-refine-tilt-axis-angle).
4. CTF estimation per tilt (torch-ctf-estimation).
5. Reconstruction (torch-reconstruct-tomogram).
6. QC: residuals per tilt, central slices in xy and xz, a check of the defocus hand.

## General rules

<!-- TODO -->
