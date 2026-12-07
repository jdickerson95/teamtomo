# Worked example: EMPIAR-10499

Public cryo-ET of chloramphenicol-treated *Mycoplasma pneumoniae* cells: 300 kV,
Cs 2.7 mm, K2 camera at 1.7005 Å/px, LZW-compressed TIFF movies of 12 frames at
0.27 e⁻/Å² per frame (3.25 e⁻/Å² per tilt), 41 tilts from −60° to +60° in 3° steps,
dose-symmetric, 10 nm gold, target defocus around −2 µm (fitted 1.4–3.9 µm).

Settings that worked, on the dose-weighted averages: window 512 px, fit range 30–7 Å,
defocus search 0.5–5 µm, linear defocus model, astigmatism on. About 3 s per image
per GPU.

What the QC showed:

- `cc_1d` was around 0.5 below 45° tilt and around 0.45 at 45–60°; the one clear
  failure had `cc_1d` near 0.14 with defocus at the 5 µm bound.
- The few images that disagreed with an independent reference by more than 0.15 µm
  were almost all at ±54–60°.
- The across-axis gradient correlated with tilt at r ≈ −0.97, confirming the hand.
- Astigmatism was tiny (median u − v about 0.02 µm), so its angles were unreliable.
- Defocus agreed with an independent per-tilt estimate to a median of 0.006 µm.
