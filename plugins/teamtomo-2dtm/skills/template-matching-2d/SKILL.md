---
name: template-matching-2d
description: "2D template matching (2DTM) with TeamTomo: simulate a template from an atomic model, search micrographs over orientations and defocus, refine detections and set a threshold from the false-positive rate. Use when the user wants to find particles in micrographs by template matching, simulate a 3D template from a PDB or mmCIF model, or refine 2DTM detections."
# not ready: keep Claude from picking this skill up on its own
disable-model-invocation: true
---

# 2D template matching

> **Planned.** This skill is an outline and is not ready for use.

Finds particles in micrographs by matching projections of a simulated template.

## Setup check

Run the `setup` skill's `check_env.py` with the environment from the config; this skill
needs the `template-matching-2d` workflow to be ready. <!-- TODO: add checks for the
apps it drives (ttsim3d for simulation, Leopard-EM for search and refinement). -->

## Inputs / outputs

| artifact | path pattern | produced / consumed | by |
|---|---|---|---|
| atomic model | `<data>/<model>.{pdb,cif}` | consumed | user |
| micrographs | `movies-to-micrographs` output | consumed | `movies-to-micrographs` |
| CTF parameters | `movies-to-micrographs` output | consumed | `movies-to-micrographs` |
| template | `<out>/template/<model>_<pixel size>Apx.mrc` | produced | this skill |
| detections | `<out>/detections/<micrograph>.csv` | produced | user |
| QC | `<out>/qc/<step>.{png,json}` | produced | this skill |

## Procedure (outline)

1. Simulate the template at the micrographs' pixel size and voltage
   (torch-calculate-electrostatic-potential or an app built on it).
2. Search each micrograph over orientations and defocus (torch-2dtm or an app built on
   it).
3. Set the detection threshold from the false-positive rate, not a fixed score.
4. Refine detections.
5. QC: score histograms against the expected noise distribution, detections overlaid
   on the micrograph.

## General rules

- Check the CTF sign convention matches between the template simulation and the
  search (see `conventions`); a mismatch inverts the template.
<!-- TODO -->
