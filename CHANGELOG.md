# Changelog

All notable changes to this project are recorded here.
Hardware and firmware releases are tagged `vX.Y.Z`; site-only changes are listed under **Unreleased** until they ship.

## [Unreleased]

### Showcase site (`site/`)
- Playable 3D hero: type `Z X C` (Rev 2) or `Q W E` + `Z X C` (Rev 0/1), or click/tap the keycaps. Keys press down, the underglow lights, and a counter runs.
- Story-first layout for Rev 2: case → rapid trigger → PCB → plan & lessons → key cutaway → art → files & build notes → history.
- One shared 1180 px frame for all sections; equal-height demos; equal three-column gallery.
- Case explode demo runs once on scroll, with a single toggle and a layer list. The range slider is gone.
- Rapid-trigger demo: a plain switch and a rapid-trigger switch receive the same finger motion side by side. Sensitivity 0.1 / 0.2 / 0.5 mm.
- Key cutaway redrawn with rest and bottomed-out states.
- Rev 2 no longer loads the `model-viewer` library (about 900 KB less).
- Fixed: background gradient hidden by `body`, Rev 2 PCB colour, art banner scaling, comparison table alignment, Rev 2 case label count in Vietnamese.

## [v2.0.0-rc1] - 2026-12-08

Pre-release: design, BOM and firmware package for Rev 0 (archived), Rev 1 and Atelier6K HE (Rev 2.0). See the [GitHub release](https://github.com/AtelierMizumi/atelier-keypad/releases/tag/v2.0.0-rc1).
