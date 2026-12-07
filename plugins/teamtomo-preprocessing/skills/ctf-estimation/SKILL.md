---
name: ctf-estimation
description: "Estimate the CTF (defocus, astigmatism, defocus gradient across tilted images, phase shift) of micrographs or tilt images with TeamTomo's torch-ctf-estimation, check the fits and flag failures. Use when the user wants defocus or CTF estimation, CTF fit QC, or a defocus-hand check with TeamTomo, for single micrographs or every image of a tilt series."
# draft: keep Claude from picking this skill up on its own until it is tested
disable-model-invocation: true
---

# CTF estimation

> **Draft.** Written from one dataset (`references/worked-example-empiar-10499.md`); not
> yet tested as a skill.

Fits the CTF of each micrograph or tilt image with `estimate_ctf`
(torch-ctf-estimation): a 1D fit of the rotationally averaged spectrum, then a 2D fit
with astigmatism and either a grid or a linear (tilted-plane) defocus model. Read the
`conventions` skill first for CTF units and sign.

## Setup check

Run the `setup` skill's `check_env.py` with the environment from the config; this skill
needs the `ctf-estimation` workflow to be ready.

## Inputs / outputs

| artifact | path pattern | produced / consumed | by |
|---|---|---|---|
| dose-weighted averages | `movies-to-micrographs` output | consumed | `movies-to-micrographs` |
| microscope parameters | headers, mdoc or user | consumed | user |
| CTF per image | `<out>/ctf/<image>.json` | produced | `tilt-series-to-tomogram`, `template-matching-2d` |
| QC | `<out>/qc/ctf_<image>.png`, `<out>/qc/ctf_summary.json` | produced | this skill |

## Procedure

1. Read pixel size, voltage, Cs and amplitude contrast from the data; never assume
   them.
2. Fit each image:

   ```python
   optical = OpticalParams(pixel_spacing_angstroms=pixel_size, voltage_kev=300.0,
                           spherical_aberration_mm=2.7, amplitude_contrast_fraction=0.07,
                           target_pixel_spacing_angstroms=pixel_size)  # no rescaling
   fitting = CTFFittingParams(defocus_grid_resolution=(1, 2, 2),
                              frequency_fit_range_angstroms=(30.0, 7.0),
                              defocus_range_microns=(0.5, 5.0),
                              patch_sidelength=512,
                              defocus_model="linear",       # tilted images
                              optimize_astigmatism=True)
   mean_ps, result_1d, result_2d = estimate_ctf(image, optical, fitting, device=device)
   ```

   - **Window** (`patch_sidelength`): larger windows give smoother spectra; 512 px
     (about 900 Å at 1.7 Å/px) worked for tilt images; the default is 256.
   - **Fit range**: from about 30 Å to a little below the expected Thon-ring limit.
   - **Defocus range**: bracket the nominal defocus generously; the result must not
     sit at a bound.
   - **Defocus model**: `"linear"` fits a tilted plane, which suits tilt images; use
     `"grid"` for flat specimens that need a spatially varying defocus.
   - Phase plates: `optimize_phase_shift=True` and, for a laser phase plate, the laser
     options (`LaserParams`, `mask_laser_axis`).
3. Save, per image: 1D defocus and its correlation (`cc_1d`), the 2D defocus (u, v,
   angle, gradient), and the fitted range.
4. QC every image and summarise the set (below).

## QC: telling good fits from bad

- Flag an image when `cc_1d` is well below the rest of the set (around 0.3 when good
  fits sit near 0.5), when defocus sits at a search bound, or when defocus jumps
  against neighbouring tilts. A failed fit typically shows both a low `cc_1d` and a
  defocus pinned at the bound.
- High tilts (beyond about ±50°) fit worse; refit flagged ones with a narrower defocus
  range centred on their neighbours rather than dropping them straight away.
- Small astigmatism (a few hundredths of a µm) has unreliable angles; only trust the
  angle when the astigmatism is clearly above the noise.
- Do not judge fits on fields that are constant across the whole set (in one run
  `cc_2d` was near zero and the envelope B was the same for every image); check the
  installed version before relying on them.

## Defocus hand and tilt geometry (tilt series)

- The fitted defocus gradient should follow the tilt: its component across the tilt
  axis correlates strongly with the tilt angle (|r| near 1), and its size approaches
  image width × tan(tilt). A correlation with the wrong sign means the tilt angles or
  the image orientation are inverted.
- The gradient directions also give the tilt axis: fit gradient = c + tan(θ) · v over
  the series; v points along the axis direction and c is the specimen's own tilt. A
  plain median of gradient directions is biased by that specimen tilt.
- Fits are per image and independent. Use the neighbouring tilts to catch outliers.

## References

- `references/worked-example-empiar-10499.md`: the settings and QC numbers from a public
  tomography dataset.
