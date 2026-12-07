# TeamTomo plugins for Claude Code

> **Draft.** These plugins are being designed and are not ready for use yet.

Claude Code plugins for processing cryo-EM and cryo-ET data with TeamTomo, on a GPU
workstation or an HPC cluster.

| plugin | what it does |
|---|---|
| `teamtomo` | **Start here.** Checks your environment, writes your config, and explains TeamTomo conventions. Installed automatically with any other plugin. |
| `teamtomo-preprocessing` | Movies to motion-corrected, dose-weighted micrographs or tilts, and CTF estimation |
| `teamtomo-tomography` | Tilt series to tomograms: alignment, CTF, reconstruction |
| `teamtomo-2dtm` | 2D template matching: simulate a template, search, refine |
| `teamtomo-maps` | Map validation: FSC, local resolution, fit-in-map |
| `teamtomo-simulation` | Simulation: potential maps from atomic models, and micrographs, movies and tilt series |

## Install

```
/plugin marketplace add teamtomo/teamtomo
/plugin install teamtomo-tomography@teamtomo
```

Then ask Claude to "set up TeamTomo" to run the `setup` skill.

Adding the marketplace clones the whole repository (about 50 MB). To check out only
`.claude-plugin` and `plugins`, add it with `claude plugin marketplace add --sparse`.

<!-- TODO: give the exact --sparse command once tested -->

Updates arrive with TeamTomo releases. Run `/plugin marketplace update teamtomo` to get
them.

## Contributing

Read `DESIGN.md` and `CONVENTIONS.md` first.
