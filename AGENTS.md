# Repository Guide for Agents

This repository is a collection of 3D-printable models by Chris Harris. It
currently contains documentation and model assets only: there is no
application code, build tooling, test suite, or CI configuration. Do not
invent scripts, commands, or tooling that are not present in the repository.

## Repository Purpose and Layout

Each top-level folder groups the files for one printable model. The repository
currently contains:

```text
.
├── README.md
├── LICENSE
├── 5-drive-nas-enclosure/
│   ├── Caddy_-_V1.stl
│   ├── Drive_Cage_-_V2.stl
│   └── Fan_Mount_V1.stl
├── mi50-blower-fan/
│   └── mi50-charris-blower-v2-Body.stl
├── optiplex-power-brick/
│   └── optiplex-power-brick-4bay.stl
└── WallHook/
    ├── WallHook.FCStd
    └── WallHook-Hook.stl
```

### Model Inventory

- **`5-drive-nas-enclosure/`** — Enclosure for a 5-drive NAS build.
  - `Caddy_-_V1.stl` — drive caddy that holds one hard drive.
  - `Drive_Cage_-_V2.stl` — cage that holds the drive caddies.
  - `Fan_Mount_V1.stl` — mount for the cooling fan.
- **`mi50-blower-fan/`** — Blower fan body for a Mi50-style graphics card; the
  model replaces or adds forced-airflow cooling for the card.
  - `mi50-charris-blower-v2-Body.stl` — blower fan body, version 2.
- **`optiplex-power-brick/`** — Power brick mount sized for a Dell Optiplex
  small form factor case; the 4-bay version holds four power bricks in place.
  - `optiplex-power-brick-4bay.stl` — power brick holder, 4-bay version.
- **`WallHook/`** — Simple wall hook for hanging light items; includes the
  FreeCAD source and printable STL.
  - `WallHook.FCStd` — FreeCAD source file.
  - `WallHook-Hook.stl` — printable hook.

## Asset and Naming Conventions

- **Printable files are STL (`.stl`).** Source CAD files are included where
  available; the existing source file is a FreeCAD `.FCStd` document
  (`WallHook/WallHook.FCStd`).
- Keep a model's source CAD file alongside its STL files in the same model
  folder when source files are available.
- **Preserve existing model files and names unless explicitly asked to change
  them.** File names are case-sensitive on Linux and may be referenced by the
  README or external links. Do not rename, move, re-export, or modify existing
  STL/FCStd assets as incidental cleanup.
- Existing naming is intentionally not standardized across the repository:
  - Folders include kebab-case (`5-drive-nas-enclosure/`, `mi50-blower-fan/`,
    `optiplex-power-brick/`) and PascalCase (`WallHook/`).
  - Files include underscore/capitalized names (`Caddy_-_V1.stl`,
    `Drive_Cage_-_V2.stl`, `Fan_Mount_V1.stl`), mixed lowercase and
    capitalized names (`mi50-charris-blower-v2-Body.stl`), lowercase
    hyphenated names (`optiplex-power-brick-4bay.stl`), and PascalCase names
    (`WallHook.FCStd`, `WallHook-Hook.stl`).
  - Version or part information is embedded in file names in several styles
    (`V1`, `V2`, `v2`, `4bay`). Do not use this as a reason to rename existing
    assets.
- For **new** models, create one descriptive top-level folder and use clear
  names for its files. Keep naming internally consistent within the new
  folder; do not retrofit old names to match a new style unless requested.
- There are currently no slicer profiles, print settings, render files, or
  other model metadata in the repository.

## README and Documentation Expectations

- `README.md` is the primary human-facing catalog of models. It lists each
  model, a short description, and a table of its files.
- When adding, removing, or renaming a model or file, update the matching
  section in `README.md` and this inventory in `AGENTS.md` so both stay
  accurate.
- When changing wording or model details, derive descriptions from the actual
  files and repository content rather than inventing specifications.
- Do not document commands, tooling, or features that are not implemented.

## Contribution Guidance

- **Existing assets:** Leave existing model files and filenames untouched
  unless the task explicitly requires changing them.
- **New models:** Add a new top-level model folder containing the printable
  STL file(s), plus the source CAD file (for example, `.FCStd`) when available.
  Add a corresponding model section and file table to `README.md`, and add the
  model to the inventory in this file.
- **Generated and bulk artifacts:** Do not commit large generated artifacts,
  duplicate exports, temporary files, or caches without explicit intent. The
  repository currently has no `.gitignore`; be deliberate about what is added.
  Render outputs from the planned pipeline should not be committed by default
  unless the task asks for them.
- **Documentation accuracy:** Keep `README.md` and `AGENTS.md` in sync with
  the repository contents. Prefer small, focused changes that preserve the
  existing structure.
- **Validation:** There are no build, lint, or test commands for this
  documentation-and-assets repository today. For documentation-only changes,
  verify file paths, names, and README references directly.

## License

All models in this repository are released under the MIT License. See
[LICENSE](LICENSE). The existing license text is Copyright (c) 2026 Chris
Harris.

## Planned Render Pipeline (Not Yet Implemented)

The broader project direction is to add a Blender-based render pipeline for
product-worthy marketing renders. The intended scope includes clean and
lifelike renders, multiple camera angles, and floating and in-situ views in a
homelab PC setting. Intended supporting tooling includes a `Taskfile`,
`pre-commit` hooks, a containerized development environment, and CI on
commits.

None of that pipeline or tooling exists in the repository yet: there are no
Blender files or scripts, `Taskfile`, pre-commit configuration, container
files, or CI workflows to run. Treat this section as planning context and
constraints only. If the pipeline is implemented, add real configuration and
update this guide and `README.md` to describe only what actually exists.
