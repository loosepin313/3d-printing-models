# Copilot instructions for `3d-printing-models`

`loosepin313/3d-printing-models` is Chris Harris's (Loosepin) collection of
3D-printable models, with a Blender render pipeline being added for
product-worthy marketing renders. `AGENTS.md` is the repository guide for
agents; this file records project-specific context and decisions that are
easy to miss. Keep both in sync if conventions change.

## Current state (verify before assuming)

- On `main`, the repository is asset-only: model folders with STL files
  (plus FreeCAD `.FCStd` source where available), `README.md`, and `LICENSE`.
  There is no render pipeline, Taskfile, pre-commit config, container, or CI
  on `main` yet.
- The pipeline is being delivered in three independent PRs from the fork
  `mattwilmott/3d-printing-models` into `loosepin313/3d-printing-models`:
  1. Docs — `AGENTS.md` (and README updates) to keep documentation accurate.
  2. Render pipeline — `renders/` (config manifest, procedural scenes,
     materials, scripts, tests, curated gallery).
  3. Tooling — `Taskfile.yml`, `.pre-commit-config.yaml`, container /
     devcontainer, and `.github/workflows/`.
- Do not assume a file, task target, or script exists because the plan says
  it will; check the branch or worktree first. Preserve independent PR layers:
  docs, pipeline, and tooling changes should stay separate unless the user
  asks to combine them.

## Australian context and full render scope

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
- Scenes are procedural (no downloaded licensed assets); the scene library is
  defined in data/config where possible so contributors can add scenes or
  tweak settings without editing Python.

## Repository conventions

- Printable assets are STL; keep source CAD (for example `.FCStd`) alongside
  the STL in the same model folder. Preserve existing model files and names
  unless explicitly asked — names are case-sensitive and may be linked
  externally.
- Existing naming is deliberately inconsistent (`kebab-case`, `PascalCase`,
  `_V1`, `v1`, `4bay`). Do not rename old assets to a new style; use clear,
  internally consistent names for new models.
- When adding, removing, or renaming a model or file, update `README.md` and
  the inventory in `AGENTS.md` together. Derive descriptions from the actual
  files, not invented specs.
- Curated final renders live in `renders/gallery/` and are committed. Working
  and bulk output (`renders/out/`) is gitignored. Do not commit caches,
  `.blend1` backups, or temporary render output.

## PR and git workflow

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

## Blender headless constraints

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

## Tooling and environment facts

- Local `docker` is an alias for Podman. Keep Dockerfile/compose syntax
  standard so Docker Desktop works on Chris's machine, and validate both
  `docker compose config` and, where feasible, a build or smoke run.
- `pre-commit` is not installed globally on the local host; use a throwaway
  virtualenv (or the container) for `pre-commit validate-config` and hook runs.
- `task` is installed locally (3.50.0). Remember Task precedence: task-level
  `vars` override CLI variables, so avoid redefining CLI-overridable variables
  inside tasks or use `--set`/explicit flags.
- The Taskfile must remain usable standalone without the render script present
  (for example when the tooling PR is checked out against `main` alone).
- Local Blender is `/usr/bin/blender`; the container is the repeatable path for
  Chris. Document the container path first in tooling docs.

## Working preferences for this project

- Requirements tend to arrive in layers. When planning, put the full
  requirements in one plan up front, ask decision questions grouped in a single
  interaction, and avoid drip-feeding scope.
- Prefer independent, reviewable PR layers (docs, pipeline, tooling) over many
  small PRs or one giant PR.
- When a child session or delegated task is blocked on a question or
  permission, resolve it via the session tools (or relay the question) rather
  than re-asking the user in a separate conversation.
- Validate changes with the smallest relevant command (for example a single
  preview render at low resolution/samples, `task --list`,
  `pre-commit validate-config`, targeted `pytest`) before claiming success.
