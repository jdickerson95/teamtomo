---
name: tilt-series-to-tomogram
description: "Turn tilt series into tomograms with TeamTomo: assemble tilt series from mdoc metadata, refine the tilt axis, align by cross-correlation then fiducial tracking, patch tracking or projection matching, and reconstruct, on a GPU workstation or Slurm cluster. Use when the user wants to align tilt series, refine a tilt axis, track gold fiducials, reconstruct tomograms, or run TeamTomo tilt-series alignment."
# draft: keep Claude from picking this skill up on its own until it is tested
disable-model-invocation: true
---

# Tilt series to tomogram

> **Draft.** Written from one dataset (`references/worked-example-empiar-10499.md`); not
> yet tested as a skill. Reconstruction with torch-reconstruct-tomogram was not part of
> that run and is not validated here yet.

Builds tilt series from per-tilt averages, refines the tilt axis, aligns the series
and reconstructs a tomogram with TeamTomo packages.

## Setup check

Run the `setup` skill's `check_env.py` with the environment from the config; this skill
needs the `tilt-series-to-tomogram` workflow to be ready. <!-- TODO: decide whether this
drives teamtomo-workflows or calls the packages directly. -->

## Inputs / outputs

| artifact | path pattern | produced / consumed | by |
|---|---|---|---|
| tilt averages | `movies-to-micrographs` output | consumed | `movies-to-micrographs` |
| CTF per tilt | `ctf-estimation` output | consumed | `ctf-estimation` |
| metadata | `<data>/<series>.mdoc` | consumed | user |
| binned stack and angles | `<out>/<series>/stack_<pixel size>Apx.mrc`, `tilts.json` | produced | this skill |
| alignment | `<out>/<series>/alignment.json` (axis angle, per-tilt shifts in Å) | produced | this skill |
| tomogram | `<out>/<series>/<series>_<pixel size>Apx.mrc` | produced | user (viewing, picking) |
| QC | `<out>/<series>/qc/<step>.{png,json}` | produced | this skill |

## Procedure

1. **Assemble.** Take tilt membership, order, angles and dose order from the mdoc, not
   from file names; ignore movies the mdoc does not list. Cumulative dose for each tilt
   comes from its position in the acquisition order times the fluence per tilt, which
   the user gives (the mdoc dose is detector counts; see `movies-to-micrographs`).
2. **Bin.** `fourier_rescale_2d` to a working pixel size (about 10 Å for alignment).
   Binning to odd sizes is supported, but check centring on one series after any
   package update.
3. **Tilt axis.** `refine_tilt_axis_angle` starting from the mdoc's per-image rotation
   angle, after a first `tiltxcorr`; recentre and refine again. Fold every result into a
   180° window around the starting value, then fix the axis at the dataset median.
4. **Coarse alignment.** `tiltxcorr` (lowpass about 40 Å) with the fixed axis. Its
   shifts are in pixels; sample translations in Å are −shift × pixel size.
5. **Fine alignment.** In order of preference when gold is present:
   - `track_fiducials` (torch-tsa-fiducial-tracking, bead diameter in Å) then
     `fit_tilt_series` (torch-tsa-fit-to-tracks): best in the worked example.
   - `align_by_projection_matching` (torch-tsa-projection-matching): match each tilt
     against lower tilts only, and keep the slab thickness close to the specimen's.
   - `tiltxcorr_patches` → `chop_tracks` → `fit_tilt_series`: weakest of the three on
     that dataset.
6. **Reconstruct.** `reconstruct_tomogram` (torch-reconstruct-tomogram) with a
   `TiltSeries`, the alignment and CTF; use `batch_size` on large volumes to bound GPU
   memory. <!-- TODO: validate on the worked example. -->
7. **QC.** Per-tilt residuals; central xy and xz slices; the defocus-hand check from
   `ctf-estimation`; a hand check of the tomogram (below).

## General rules

- The tilt axis is only defined modulo 180°. Averaging fits from both sides of the
  wrap gives nonsense (two fits at 175.5° and −4.3° average to about 85°); fold first.
- An mdoc header's tilt-axis angle can be rotated 90° from the raw frames when the
  acquisition software saved rotated images. Start from the per-image rotation angle
  and confirm by refinement.
- Sample-tilt estimation during cross-correlation can return large, wrong values and
  degrade shifts; treat it as a diagnostic and cross-check against the CTF defocus
  gradient.
- Projection matching against all other tilts drifts; against lower tilts it converges
  in a few sweeps. A slab much thicker than the specimen drifts and a thinner one
  biases the result, so re-detect it each sweep.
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
