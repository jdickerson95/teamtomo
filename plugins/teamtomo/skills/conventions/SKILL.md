---
name: conventions
description: "TeamTomo's conventions for Fourier transforms (rfft shapes, centring, inverse sizes), rotations and coordinate order, CTF sign and units, devices, and what primitives do versus apps. Use whenever writing, reviewing or debugging Python that calls TeamTomo packages (torch-fourier-slice, torch-ctf, torch-grid-utils, torch-fourier-filter and the other torch-* packages), when a TeamTomo result looks shifted, mirrored, inverted or off by one pixel, or when combining TeamTomo with files or code from other cryo-EM software."
---

# TeamTomo conventions

The rules TeamTomo packages follow. Breaking one of them rarely raises an error: it
gives a result that is shifted, mirrored, inverted or one pixel too small. Check code
that calls TeamTomo against this list before trusting its output.

## Fourier transforms

- **Pass the real-space shape with any DFT.** Functions that take an rFFT also take
  `image_shape` (the real-space shape before the FFT) and `rfft`. A width-`2k` and a
  width-`2k + 1` array both have `k + 1` rFFT columns, so the real width cannot be
  recovered from the rFFT. Never compute it as `2 * (w_rfft - 1)`.
- **Every inverse rFFT passes `s=`** (the real-space shape), or odd sizes come back one
  pixel short.
- **The centre is at `n // 2`.** `ifftshift` a centred array before the forward FFT;
  `fftshift` after the inverse.
- Build frequency grids from the real shape: `torch_grid_utils.fftfreq_grid(
  image_shape=..., rfft=..., fftshift=..., norm=...)` and `rfft_shape(image_shape)`.
- Code that only supports even (or square, or cubic) sizes raises for other sizes; it
  never guesses.

## Rotations and coordinates

- Arrays are indexed `(z, y, x)` (or `(y, x)` in 2D), as in PyTorch.
- In `torch-fourier-slice`, rotation matrices left-multiply column vectors of xyz
  coordinates (zyx with `zyx_matrices=True`). Each projection is of the volume rotated
  by its matrix (an active rotation), viewed along z.
- The rFFT-level functions (`extract_central_slices_rfft_3d` and friends) take the
  passive rotation: pass `rotations.mT` to match `project_3d_to_2d(volume, rotations)`.
  Check the docstring of the version you have installed.

## CTF (torch-ctf)

- Units: defocus in µm, positive is underfocus; voltage in kV; spherical aberration in
  mm; amplitude contrast as a fraction in [0, 1]; phase shift and astigmatism angle in
  degrees; pixel size in Å per pixel.
- Astigmatism angle 0 puts `defocus_u` along x (older docstrings said y; check the
  installed version). Where a TeamTomo function or result has a single `astigmatism`
  value, it is half the difference, (u − v) / 2. Some file formats store u − v.
- Sign: positive electrostatic potential multiplied by the CTF at underfocus gives a
  dark image, as in a raw micrograph. Data or code that assumes contrast-inverted
  images uses the opposite sign.
- The sign flipped after torch-ctf 0.6.0 (the change first ships in 0.7). 0.6.x and 0.7
  give opposite signs, so mixing them inverts templates and CTF corrections. Check
  that every tool in an environment uses the same `torch-ctf`.

## Units elsewhere

Pixel sizes and distances in Å, dose in e⁻/Å², B-factors in Å². "Dose" in TeamTomo
functions means fluence on the sample; the dose recorded in mdoc files or counted in
frames is what reached the detector and is lower behind an energy filter. `fftfreq_grid` returns
frequencies in cycles per sample (Nyquist is 0.5), or in 1/Å when `spacing` is the pixel
size in Å. Its `norm=True` means the magnitude of each frequency vector, not a
normalisation.

## Devices

Keep all tensors for one call on the same device. Functions build their output on the
device of their main tensor input (torch-ctf uses `defocus`) and raise when another
tensor argument is elsewhere; read the docstring when unsure.

## Primitives and apps

TeamTomo primitives take tensors and calculate. They do not read or write files, hold
default data tables, or know about file formats. Reading files, choosing defaults and
writing results belong in the script or app that calls them.

## Versions

APIs change between TeamTomo releases. Run the `setup` skill's `check_env.py` to see
installed versions, and read the docs for those versions rather than assuming the
latest.
