---
name: simulate-images
description: "Simulate cryo-EM micrographs, movies and cryo-ET tilt series from a potential map with TeamTomo: multislice exit wave, objective aperture, CTF (including phase plates), envelopes, dose weighting, detector MTF and Poisson noise, with ground truth for testing processing. Use when the user wants simulated micrographs, movies or tilt series, ground-truth test data for motion correction, CTF estimation, alignment or template matching, or to differentiate through image formation."
# draft: keep Claude from picking this skill up on its own until it is tested
disable-model-invocation: true
---

# Simulate images

> **Draft.** Needs torch-simulate-image from teamtomo#131, which is not released yet.
> The example notebooks in that package show complete runs.

Turns a potential map into images: exit wave by multislice (torch-scattering), then
torch-simulate-image's pipeline (aperture → CTF → intensity → envelopes → dose
weighting → fluence → Poisson noise → detector MTF). For tilt series and movies this
skill writes the acquisition loop, which the package does not provide.

## Setup check

Run the `setup` skill's `check_env.py` with the environment from the config; this skill
needs the `simulate-images` workflow to be ready.

## Inputs / outputs

| artifact | path pattern | produced / consumed | by |
|---|---|---|---|
| potential map | `simulate-volume` output | consumed | `simulate-volume` |
| simulation config | `<out>/simulation.json` (`MicrographSimulationConfig` per image) | produced | this skill |
| images | `<out>/images/<name>.mrc` (micrographs, tilts or movie frames) | produced | processing skills |
| ground truth | `<out>/truth.json` (defocus, tilt, dose, shifts, poses) | produced | user (scoring) |
| QC | `<out>/qc/<step>.{png,json}` | produced | this skill |

## Procedure

1. **Micrograph.** Exit wave with `multislice(potential, pixel_size=..., voltage=...)`,
   then `simulate_micrograph(exit_wave, config, draw_index=i)`.
   `MicrographSimulationConfig` takes `pixel_size` (Å) and sub-configs: `ctf`
   (`voltage_kv`, `defocus_um`, `astigmatism_um` as (u − v) / 2, Cs, amplitude contrast,
   phase shift or a laser phase plate), `objective_aperture`, `fluence`
   (`dose_e_per_A2` for this image), `poisson` (`seed`), `dqe` (detector MTF),
   `dose_weight`, `envelope`.
2. **Tilt series.** For each tilt in acquisition order: `tilt_volume(volume, tilt_deg,
   detector_rotation_deg=<tilt axis angle>, fill_value=<ice potential>)` → multislice →
   image. Track cumulative dose yourself: set `dose_weight` from the dose before and
   after this tilt, in the tilt scheme's order (e.g. dose-symmetric).
3. **Movies.** Compute the CTF-applied intensity once per tilt, apply the motion you
   want as ground truth, then `simulate_micrograph_from_intensity(..., skip_ctf=True)`
   per frame with that frame's dose window and `fluence`.
4. Write images, the config and the ground truth; QC with a clean (noise-free) image
   next to the noisy one and its power spectrum against the expected CTF.

## General rules

- With a seed set, every image or frame needs its own `draw_index`; never share one
  random generator across images.
- Do not enable both the dose envelope and dose weighting; that counts radiation
  damage twice.
- `FluenceConfig` is the dose of this image or frame; `DoseWeightConfig` is cumulative
  dose. Mixing them up gives the wrong noise level or damage.
- Fluence normalises by each image's mean intensity, so intensity loss with thickness
  or tilt is divided out; it is not modelled.
- FFTs are periodic and nothing is padded for you: pad the box by at least the CTF
  delocalisation (tens of nm at a few µm defocus) or features wrap around.
- The simulation pixel is the detector pixel: there is no oversample-then-bin step, and
  MTF curves are in cycles per detector pixel.
- Not modelled yet: inelastic scattering and energy filters, absorption, support film,
  gain and hot pixels, EER, beam-induced motion (build it as ground truth).
