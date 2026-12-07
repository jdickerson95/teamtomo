# Worked example: EMPIAR-10499

Dataset: see `ctf-estimation`'s worked example (300 kV, 1.7005 Å/px, 41 tilts ±60° in
3° steps, dose-symmetric, 3.25 e⁻/Å² per tilt, 10 nm gold, 65 series).

- **Assembly**: membership and order from the mdoc; one extra 0° movie per series was
  not in the mdoc and was ignored. Stacks binned to 10 Å.
- **Tilt axis**: refined from the mdoc per-image rotation angle (about 175.7°; the
  header's value was rotated 90°), folded into a 180° window, fixed at the dataset
  median (175.6°). Per-series refinement agreed with an independent reference to a
  median of 0.1° (MAD 0.3°); the CTF-gradient estimate of the axis agreed to MAD 0.6°.
- **Coarse alignment**: `tiltxcorr`, lowpass 40 Å, about 45 s per series including
  axis refinement.
- **Fine alignment**, per-tilt shift error across the axis against an independent
  fiducial alignment: gold tracking 1.5 Å, projection matching 6.2 Å, patch tracking
  about 13 Å, coarse cross-correlation alone 25.6 Å. The gold tracker also caught a
  mistracked high tilt in the independent alignment.
- **Downstream**: subtomogram averages from TeamTomo alignments matched those from an
  independent pipeline to within run-to-run variation.
- **teamtomo-workflows** was validated on one series of this dataset (00254): its
  reconstruction from an existing alignment correlated at 0.995 with an independent
  reconstruction of the same alignment, and its alignment from scratch reached a
  gold-bead reprojection error of about 1 px, with the tilt axis within 0.2° of an
  independent fiducial alignment and defocus within 0.02 µm.
