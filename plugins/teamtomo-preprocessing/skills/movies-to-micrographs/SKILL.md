---
name: movies-to-micrographs
description: "Process raw movies (MRC, TIFF or EER) into motion-corrected, dose-weighted micrographs or tilt images with TeamTomo, including gain orientation, defect correction and corrupt-file checks, on a GPU workstation or Slurm cluster. Use when the user wants motion correction, frame alignment, gain or defect handling, or dose weighting with TeamTomo."
# draft: keep Claude from picking this skill up on its own until it is tested
disable-model-invocation: true
---

# Movies to micrographs

> **Draft.** Written from one dataset (see `references/` in `ctf-estimation`); not yet
> tested as a skill.

Checks the gain reference and detector defects, aligns movie frames
(torch-motion-correction), and writes dose-weighted averages plus even/odd half sums
for each movie. CTF estimation is the next skill, `ctf-estimation`.

## Setup check

Run the `setup` skill's `check_env.py` with the environment from the config; this skill
needs the `movies-to-micrographs` workflow to be ready. TIFF movies also need
`tifffile` and `imagecodecs`, and mdoc metadata needs `mdocfile`; these are not
TeamTomo dependencies.

## Inputs / outputs

| artifact | path pattern | produced / consumed | by |
|---|---|---|---|
| movies | `<data>/*.{mrc,tif,tiff,eer}` | consumed | user |
| gain reference | `<data>/gain.*` | consumed | user |
| metadata | `<data>/*.mdoc` | consumed | user |
| gain orientation and defect list | `<out>/qc/gain.json`, `<out>/qc/defects.json` | produced | this skill |
| averages | `<out>/average/{,even/,odd/}<movie>.mrc` | produced | `ctf-estimation`, `tilt-series-to-tomogram`, `template-matching-2d` |
| trajectories | `<out>/motion/<movie>.json` | produced | this skill (QC) |
| QC | `<out>/qc/<step>.{png,json}` | produced | this skill |

## Procedure

1. **Metadata.** Read pixel size, voltage and frames per movie from the movie headers
   and mdoc. **Ask the user for the fluence on the sample** (e⁻/Å² per movie, or per tilt
   for tomography) and divide it by the frame count for the dose per frame. Do not
   take it from the mdoc dose or dose rate, or from the counts in the frames (see
   General rules).
2. **Corrupt files.** Decode every frame (every TIFF strip) of every movie before the
   run. Damaged compressed strips can leave the file size unchanged, and some readers
   skip them silently.
3. **Gain orientation.** Sum a few dozen random movies, multiply by each flip and
   rotation of the gain, and score the residual fixed pattern: std of the high-passed
   sum divided by sqrt(mean). The lowest score wins. Differences can be only a few
   percent, so use many movies.
4. **Defects.** In the gain-corrected sum, flag pixels far from their local median
   (hot) and zero-count pixels where the local median is high (dead). Replace each with
   the mean of its good neighbours before alignment.
5. **Motion correction.** `estimate_local_motion` then `correct_motion`
   (torch-motion-correction). Starting values from one tomography dataset at 1.7 Å/px:

   ```python
   field, _ = estimate_local_motion(
       image=movie, pixel_spacing=pixel_size,           # Å
       deformation_field_resolution=(3, 1, 1),          # (t, y, x) control points
       patch_sampling=PatchSamplingConfig(patch_shape=(1024, 1024)),
       fourier_filter=FourierFilterConfig(b_factor=500, frequency_range=(500.0, 10.0)),  # Å², Å
       optimization=OptimizationConfig(max_iterations=100, optimizer_type="adam",
                                       loss_type="mse", optimizer_kwargs={"lr": 0.2}),
       device=device,
   )
   corrected = correct_motion(movie, field, pixel_size, device=device)
   ```

   Defaults changed in teamtomo#198 (B-spline resampling, equal patch weighting);
   recheck these values against the installed version.
6. **Dose weighting.** `dose_weight_movie` (torch-fourier-filter) on the rFFT of the
   corrected frames, with `image_shape`, `pixel_size`, `dose_per_frame` and `voltage`.
   For a tilt series, weight within each tilt only (`pre_exposure=0`) and apply the
   accumulated dose from earlier tilts downstream, or pass the tilt's pre-exposure here;
   never do both.
7. **Outputs.** Write the dose-weighted average and even/odd half sums with the pixel
   size in the header, plus the trajectory per movie. Mark a movie done only after its
   last output is written, and have workers log failures and continue.
8. **QC.** Drift trajectories, total path length per movie, and even/odd FRC of the
   averages in a few resolution bands.

## General rules

- **Recorded dose is detector counts, not fluence on the sample.** The mdoc's dose
  and dose-rate fields and the counts in the movie frames measure electrons that
  reached the detector. With an energy filter, the slit removes inelastically
  scattered electrons, so the recorded value undercounts the fluence, and by more for
  thicker specimens; coincidence loss lowers counts further. Dose weighting needs the
  fluence on the sample, so ask the user for it (from their beam calibration or
  nominal exposure setting). If they only have the mdoc value, say it is a lower bound
  and record which number was used.
- If the fixed-pattern score barely changes between gain orientations, the movie count
  is too low; add movies rather than picking the marginal winner.
- Trajectories that are exactly zero for a whole movie mean the alignment did not run
  or failed, not that the stage was still.
- Speed is dominated by reading compressed TIFFs plus estimation; expect seconds per
  movie per GPU, and spread movies over all GPUs.
