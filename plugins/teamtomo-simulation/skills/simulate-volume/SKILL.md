---
name: simulate-volume
description: "Simulate a 3D electrostatic potential map (in volts) from an atomic model (PDB or mmCIF) with TeamTomo, with elemental or bonded scattering factors, B-factors, occupancies and optional solvent, at a chosen pixel size and box. Use when the user wants a template or reference map from a structure, a simulated specimen volume to image, or a potential map with ice or solvent."
# draft: keep Claude from picking this skill up on its own until it is tested
disable-model-invocation: true
---

# Simulate a volume from an atomic model

> **Draft.** The solvent step needs torch-calculate-electrostatic-potential from
> teamtomo#131, which is not released yet.

Reads an atomic model, prepares it (bonding environments, centring, rotation), and
computes the electrostatic potential on a grid with torch-calculate-electrostatic-potential.
The result feeds `simulate-images` or `template-matching-2d`.

## Setup check

Run the `setup` skill's `check_env.py` with the environment from the config; this skill
needs the `simulate-volume` workflow to be ready. Reading models needs `mmdf`.

## Inputs / outputs

| artifact | path pattern | produced / consumed | by |
|---|---|---|---|
| atomic model | `<data>/<model>.{pdb,cif}` or a PDB ID | consumed | user |
| potential map | `<out>/<model>_<pixel size>Apx.mrc` (volts) | produced | `simulate-images`, `template-matching-2d` |
| QC | `<out>/qc/volume_<model>.{png,json}` | produced | this skill |

## Procedure

1. Read the model with `mmdf.read` (file path or `"pdb:<id>"`).
2. Prepare it with torch-structure-manipulation: `annotate_bonding_environments`
   (needed for bonded scattering factors), `center_structure`, and `apply_rotation` /
   `apply_translation` for placement; then build an `AtomicStructure`.
3. Choose the grid (`GridConfig`): voxel size equal to the target pixel size (Å), and a
   box that covers the model plus padding. For maps that will be Fourier-transformed
   or compared with TeamTomo projections, use `GridConfig.from_fft_centered` so the
   centre sits at N // 2 (see `conventions`). `from_grid_shape_and_voxel_size` centres
   at (N − 1) / 2, half a voxel off for even N.
4. Compute the potential with `potential_from_structure_3d(structure, grid,
   scattering_factors="peng_bonded", bonded_fallback="elemental")`, or
   `"peng_elemental"`. Atoms without bonded parameters fall back to elemental with a
   warning; count how many.
5. Optional solvent: `solvated_potential_from_structure_3d(..., model_water_potential=True,
   solvent_model="constant" or "shang_sigworth", ice_potential_V=3.6, probe_radius=1.4)`.
   Its default is dry, so ask for solvent explicitly.
6. Write the MRC with the voxel size in the header. QC: central slices, the mean
   potential in the solvent region, and the number of fallback atoms.

## General rules

- Mixed versions of torch-structure-manipulation can change bonded-environment keys
  so that most atoms silently fall back to elemental factors; check the fallback
  count, not just that the map looks reasonable.
- With solvent on, the ice thickness is the box's z extent; set the box to the ice
  you mean, not a cube by default.
- Van der Waals radii for the solvent model cover only common biological elements
  (and gold); other elements get no excluded volume.
- The solvent geometry step is slow on CPU for large boxes; use a GPU.
