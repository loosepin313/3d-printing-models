# Repository Guide for Agents

This repository is a collection of 3D-printable models by Chris Harris
(Loosepin), with a Blender render pipeline being added for product-worthy
marketing renders. Treat this file as the repository guide for people and
agents; keep it in sync if conventions change.

On `main` the repository is still asset-only: model folders with STL files
(plus FreeCAD `.FCStd` source where available), `README.md`, and `LICENSE`.
Do not assume a file, task target, or script exists because a plan describes
it; check the branch or worktree first.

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
  duplicate exports, temporary files, or caches without explicit intent. Working
  render output (`renders/out/`) is ignored once the tooling lands; curated
  final renders belong in `renders/gallery/`. Be deliberate about what is added
  if no `.gitignore` is present on the branch you are working on.
- **Documentation accuracy:** Keep `README.md` and `AGENTS.md` in sync with
  the repository contents. Prefer small, focused changes that preserve the
  existing structure.
- **Validation:** On `main` there are no build, lint, or test commands yet. For
  documentation-only changes, verify file paths, names, and README references
  directly. Once the tooling branch lands, use the Taskfile targets (`task lint`,
  `task validate`, `task test`).

## License

All models in this repository are released under the MIT License. See
[LICENSE](LICENSE). The existing license text is Copyright (c) 2026 Chris
Harris.

## Render Pipeline Direction (Being Added)

The broader project direction is to add a Blender-based render pipeline for
product-worthy marketing renders. The intended scope includes clean and
lifelike renders, multiple camera angles, and floating and in-situ views in a
homelab PC setting. Supporting tooling includes a `Taskfile`, `prek` hooks,
`uv`-managed Python, a containerized development environment, and CI on
commits.

The work is being delivered in independent PRs from the fork
`mattwilmott/3d-printing-models` into `loosepin313/3d-printing-models`:

1. Docs — this file, `README.md` updates.
2. Render pipeline — `renders/` (config manifest, procedural scenes,
   materials, scripts, tests, curated gallery).
3. Tooling — `Taskfile.yml`, `prek` hook config, container / devcontainer,
   and `.github/workflows/`.

On `main` those files may not exist yet. Treat this section as planning
context and constraints until the tooling and render branches land; then
update this guide to describe only what actually exists. Preserve independent
PR layers (docs, pipeline, tooling) unless the user asks to combine them.

## Australian Context and Full Render Scope

All scenes, props, lighting, and copy must follow **Australian norms**, not
US/EU defaults:

- Christmas is in summer — outdoor barbies, beach, pool, cricket, summer
  garden. **Never** add snow, fireplaces, radiators, or winter-Christmas
  motifs.
- Australian fittings and cues: 240 V GPOs with switches, metric dimensions,
  right-hand-drive vehicles, Colorbond and weatherboard homes, Hills hoist,
  Australian flora, and coffee machines where they fit.
- Default sun/sky and seasonal lighting assume the **Southern Hemisphere**
  (summer = December–February).

The approved scope is broad and was refined over several rounds — do not
quietly narrow it:

- **Scene families:** clean studio and floating product shots; build-plate
  and in-printer shots; lifelike workbench; homelab PC; home office; office;
  server room; 4WD engine bay; car dashboards (Nissan Patrol-inspired and
  Subaru Forester-inspired generic, RHD cabins); household interiors
  (loungeroom, bathroom, laundry, bedroom, kids bedroom, play room, garage);
  and outdoor scenes (backyard, beach, golf course, racetrack, pool, garden
  shed, outdoor seating area, driveway).
- **Filament presets:** `petg`, `petg_hs_matte`, `petg_cf`, `pla`, `pla_silk`,
  `tpu` — each accepts a colour.
- **Printer presets:** BambuLab P2S and Elegoo Centauri Carbon. Every model
  gets build-plate renders and in-printer renders for its declared printer(s).
- **Views and tiers:** multiple angles (hero 3/4, front, side, top, rear/detail)
  with both floating (clean) and installed/in-situ lifelike views; fast
  `preview` and high-quality `final` tiers, deterministic seeds, and a
  metadata sidecar per render.
- **Gallery:** curated final renders live in `renders/gallery/` and are
  committed. Working and bulk output (`renders/out/`) is gitignored. Do not
  commit caches, `.blend1` backups, or temporary render output.
- Scenes are procedural (no downloaded licensed assets); the scene library is
  defined in data/config where possible so contributors can add scenes or
  tweak settings without editing Python.

## Blender Headless Constraints

- Runs headless only: `blender --background --python <script> -- <args>`.
- Local host has Blender 5.2.6 LTS at `/usr/bin/blender`; the container pins
  an official Blender LTS release. Keep scripts compatible with both.
- CPU Cycles only on the local host (no NVIDIA GPU); GPU is optional.
- The OCIO config mismatch warning Blender 5.2 prints on startup is harmless
  (falls back to the Standard view); do not chase it.
- Import STLs with `bpy.ops.wm.stl_import(filepath=..., global_scale=0.001,
  use_mesh_validate=True)` (STLs are in millimetres).
- Light energies must be scaled to model size. At the canonical 0.25 m model
  size, the first-pass ~400 W lights were massively overexposed; the tuned
  scale is roughly 0.03×. Validate exposure with a small test render before
  committing scene changes.
- PyYAML, NumPy, and Pillow are available inside the pipeline's Python
  environment; do not add heavy external dependencies without need.
- Create parent directories before writing files.

## Tooling and Environment Facts

- Python dependencies and virtual environments are managed with **`uv`**
  (`uv sync`, `uv run <cmd>`, `uv venv`). `prek` is installed as a `uv` tool
  (`uv tool install prek`) or run ad hoc with `uvx prek`; it is not a project
  dependency.
- Git hooks use **`prek`** (Rust drop-in replacement for `pre-commit`):
  `prek install --prepare-hooks`, `prek run --all-files`,
  `prek validate-config`. The hook config stays compatible with the
  `.pre-commit-config.yaml` format where useful, or use `prek.toml`
  (`prek util yaml-to-toml`). Do not add new `pre-commit` invocations.
- On a fresh host, `uv` may live at `~/.local/bin/uv`; use `uvx prek ...` or
  `uv tool run prek ...` without a global install.
- Local `docker` is an alias for Podman. Keep Dockerfile/compose syntax
  standard so Docker Desktop works on Chris's machine, and validate both
  `docker compose config` and, where feasible, a build or smoke run.
- `task` is installed locally (3.50.0). Remember Task precedence: task-level
  `vars` override CLI variables, so avoid redefining CLI-overridable variables
  inside tasks or use `--set`/explicit flags.
- The Taskfile must remain usable standalone without the render script present
  (for example when the tooling PR is checked out against `main` alone).
- Local Blender is `/usr/bin/blender`; the container is the repeatable path for
  Chris. Document the container path first in tooling docs.

## PR and Git Workflow

- The upstream repo is read-only for the current account; push branches to the
  fork `mattwilmott/3d-printing-models` (remote `fork`) and open PRs from the
  fork against `loosepin313/3d-printing-models:main`.
- Use the GitHub noreply identity
  `Matt Wilmott <606612+mattwilmott@users.noreply.github.com>` for commits and
  pushes; a private email address causes GitHub push rejection (`GH007`).
- Pass PR titles/bodies via a UTF-8 Markdown file (`gh pr create --body-file`
  or `gh api -F body=@path`), not shell interpolation. Read the saved Markdown
  back before reporting success.
- Do **not** add a PR Agent assessment block (the assessment setting is off).
  Preserve any existing assessment block unchanged when editing unrelated PR
  content.
- Do **not** add a `Co-authored-by` trailer to commits for this project.

## Working Preferences

- Requirements tend to arrive in layers. When planning, put the full
  requirements in one plan up front, ask decision questions grouped in a single
  interaction, and avoid drip-feeding scope.
- Prefer independent, reviewable PR layers (docs, pipeline, tooling) over many
  small PRs or one giant PR.
- Prefer portable instruction files such as `AGENTS.md` over tool-specific
  files like `.github/copilot-instructions.md`.
- Validate changes with the smallest relevant command (for example a single
  preview render at low resolution/samples, `task --list`,
  `uvx prek validate-config`, targeted `uv run pytest`) before claiming
  success.
