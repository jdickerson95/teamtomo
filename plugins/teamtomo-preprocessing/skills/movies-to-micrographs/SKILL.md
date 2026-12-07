---
name: movies-to-micrographs
description: "Process raw movies (MRC, TIFF or EER) into motion-corrected micrographs or tilt images and estimate per-image CTF parameters with TeamTomo, on a GPU workstation or Slurm cluster. Use when the user wants motion correction, frame alignment, dose weighting or CTF estimation with TeamTomo."
# not ready: keep Claude from picking this skill up on its own
disable-model-invocation: true
---

# Movies to micrographs

> **Planned.** This skill is an outline and is not ready for use.

Aligns movie frames, sums them with dose weighting, and estimates the CTF of each
micrograph or tilt image.

## Setup check

Run the `setup` skill's `check_env.py` with the environment from the config; this skill
needs the `movies-to-micrographs` workflow to be ready. <!-- TODO: decide which app this
drives (RIPPLE) and add its check. -->

## Inputs / outputs

| artifact | path pattern | produced / consumed | by |
|---|---|---|---|
| movies | `<data>/*.{mrc,tif,tiff,eer}` | consumed | user |
| gain reference | `<data>/gain.*` | consumed | user |
| micrographs or tilts | `<out>/micrographs/<name>.mrc` | produced | `tilt-series-to-tomogram`, `template-matching-2d` |
| CTF parameters | `<out>/ctf/<name>.json` | produced | `tilt-series-to-tomogram`, `template-matching-2d` |
| QC | `<out>/qc/<step>.{png,json}` | produced | this skill |

## Procedure (outline)

1. Read pixel size, voltage, dose and frame count from the movie headers or metadata
   (mdoc); ask only for what is missing.
2. Check the gain reference orientation on one movie before processing all of them.
3. Motion correction (torch-motion-correction or an app built on it), with dose
   weighting from the measured dose.
4. CTF estimation (torch-ctf-estimation).
5. QC: power spectrum with fitted CTF rings, drift traces, defocus and fit-resolution
   distributions.

## General rules

<!-- TODO: lessons on gain orientation, dose units on energy-filtered data, EER
grouping. -->
