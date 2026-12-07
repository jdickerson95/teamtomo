---
name: validate-map
description: "Validate cryo-EM maps with TeamTomo: Fourier shell correlation between half maps, local resolution, and fitting one map into another. Use when the user wants an FSC curve or resolution estimate, a local-resolution map, or to align or fit one map into another with TeamTomo."
# not ready: keep Claude from picking this skill up on its own
disable-model-invocation: true
---

# Validate a map

> **Planned.** This skill is an outline and is not ready for use.

Measures map quality with TeamTomo packages.

## Setup check

Run the `setup` skill's `check_env.py` with the environment from the config; this skill
needs the `validate-map` workflow to be ready.

## Inputs / outputs

| artifact | path pattern | produced / consumed | by |
|---|---|---|---|
| half maps | `<data>/*half*.mrc` | consumed | user |
| mask | `<data>/*mask*.mrc` | consumed (optional) | user |
| FSC curve | `<out>/fsc.{csv,png}` | produced | user |
| local resolution map | `<out>/local_resolution.mrc` | produced | user |
| fitted map and transform | `<out>/fit/` | produced | user |

## Procedure (outline)

1. Check both half maps share box size, pixel size and origin.
2. FSC (torch-fourier-shell-correlation), with and without the mask.
3. Local resolution (torch-local-resolution).
4. Fit-in-map (torch-fit-in-map) when a second map or model is given.
5. QC: FSC plot with the 0.143 line, local-resolution slices.

## General rules

<!-- TODO -->
