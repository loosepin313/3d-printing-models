#!/usr/bin/env python3
"""Render marketing images for the models in this repository with Blender.

Scenes, styles, angles and lighting live in ``render/scenes.yaml`` so they can
be edited or extended without touching this script.

Run headlessly from the repository root:

    blender --background --python scripts/render.py -- --model WallHook --style clean --scene floating

Images are written to ``renders/<model>/<stl-stem>/<style>-<scene>/<angle>.png``
relative to the repository root unless ``--output`` is given. Nothing under
``renders/`` is tracked by git.
"""

from __future__ import annotations

import argparse
import copy
import math
import sys
from pathlib import Path

try:
    import bpy
    from mathutils import Vector
except ImportError as exc:  # pragma: no cover - only runs inside Blender
    raise SystemExit(
        "Run this script with Blender: "
        "blender --background --python scripts/render.py -- [options]"
    ) from exc

try:
    import yaml
except ImportError as exc:  # pragma: no cover - only runs inside Blender
    raise SystemExit(
        "PyYAML is required to read render/scenes.yaml. Install PyYAML for "
        "Blender's Python or run the script inside the project container."
    ) from exc


REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SCENES_FILE = REPO_ROOT / "render" / "scenes.yaml"
DEFAULT_OUTPUT = "renders"
DEFAULT_ENGINE = "CYCLES"
DEFAULT_MODEL_SIZE_M = 0.25


def load_scenes(path: Path) -> dict:
    try:
        with path.open("r", encoding="utf-8") as handle:
            data = yaml.safe_load(handle)
    except FileNotFoundError as exc:
        raise SystemExit(f"Scene file not found: {path}") from exc
    except yaml.YAMLError as exc:
        raise SystemExit(f"Could not parse scene file {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise SystemExit(f"Scene file {path} must contain a mapping")
    for section in ("angles", "styles", "scenes"):
        if not isinstance(data.get(section), dict) or not data[section]:
            raise SystemExit(
                f"Scene file {path} must define a non-empty '{section}' mapping"
            )
    defaults = data.get("defaults") or {}
    if not isinstance(defaults, dict):
        raise SystemExit(f"'defaults' in {path} must be a mapping")
    for scene_name, scene in data["scenes"].items():
        if not isinstance(scene, dict) or "environment" not in scene:
            raise SystemExit(
                f"Scene {scene_name!r} in {path} must define an 'environment' mapping"
            )
    return data


def merge_mapping(base: dict, override: dict) -> dict:
    merged = copy.deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = merge_mapping(merged[key], value)
        else:
            merged[key] = copy.deepcopy(value)
    return merged


def scene_settings(config: dict, scene_name: str, style_name: str) -> dict:
    scene = config["scenes"][scene_name]
    settings = copy.deepcopy(scene)
    styles = scene.get("styles") or {}
    style_override = styles.get(style_name) or {}
    if not isinstance(style_override, dict):
        raise SystemExit(
            f"Scene {scene_name!r} override for style {style_name!r} must be a mapping"
        )
    for key, value in style_override.items():
        if key == "environment":
            settings["environment"] = merge_mapping(
                settings.get("environment") or {}, value or {}
            )
        elif isinstance(value, dict) and isinstance(settings.get(key), dict):
            settings[key] = merge_mapping(settings[key], value)
        else:
            settings[key] = copy.deepcopy(value)
    return settings


def srgb_channel_to_linear(value: float) -> float:
    if value <= 0.04045:
        return value / 12.92
    return ((value + 0.055) / 1.055) ** 2.4


def parse_hex_color(value: str) -> tuple[float, float, float]:
    text = str(value).strip().lstrip("#")
    if len(text) == 3:
        text = "".join(ch * 2 for ch in text)
    if len(text) != 6:
        raise ValueError(f"Expected a 3- or 6-digit hex colour, got {value!r}")
    try:
        channels = [int(text[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    except ValueError as exc:
        raise ValueError(f"Invalid hex colour {value!r}") from exc
    return tuple(srgb_channel_to_linear(c) for c in channels)


def hex_color(value: str) -> tuple[float, float, float]:
    """Return an sRGB hex colour as linear RGB for shader inputs."""
    return parse_hex_color(value)


def discover_models(repo_root: Path) -> dict[str, list[Path]]:
    models: dict[str, list[Path]] = {}
    for entry in sorted(repo_root.iterdir()):
        if not entry.is_dir() or entry.name.startswith("."):
            continue
        stls = sorted(
            p
            for p in entry.iterdir()
            if p.is_file() and p.suffix.lower() == ".stl"
        )
        if stls:
            models[entry.name] = stls
    return models


def resolve_stl_targets(
    models: dict[str, list[Path]],
    requested_models: list[str] | None,
    stl_filters: list[str] | None,
) -> list[tuple[str, Path]]:
    targets: list[tuple[str, Path]] = []
    lookup = {name.lower(): name for name in models}

    if requested_models:
        for raw in requested_models:
            candidate = Path(raw)
            if candidate.suffix.lower() == ".stl":
                if candidate.is_absolute():
                    path = candidate
                else:
                    path = REPO_ROOT / candidate
                if not path.is_file():
                    raise SystemExit(f"STL file not found: {path}")
                try:
                    rel = path.resolve().relative_to(REPO_ROOT)
                    model_name = rel.parts[0] if len(rel.parts) > 1 else path.parent.name
                except ValueError:
                    model_name = path.parent.name
                targets.append((model_name, path))
                continue
            key = raw.lower()
            if key not in lookup:
                available = ", ".join(sorted(models)) or "(none)"
                raise SystemExit(
                    f"Unknown model {raw!r}. Available models: {available}"
                )
            model_name = lookup[key]
            for stl in models[model_name]:
                targets.append((model_name, stl))
    else:
        for model_name in sorted(models):
            for stl in models[model_name]:
                targets.append((model_name, stl))

    if stl_filters:
        wanted = {f.lower() for f in stl_filters}
        filtered = []
        for model_name, path in targets:
            if path.name.lower() in wanted or path.stem.lower() in wanted:
                filtered.append((model_name, path))
        targets = filtered
        if not targets:
            raise SystemExit(
                f"No STL files matched --stl filters: {', '.join(sorted(stl_filters))}"
            )

    if not targets:
        raise SystemExit(
            "No models with STL files found. New models must be added as a "
            "top-level folder containing at least one .stl file."
        )
    return targets


def parse_angles(raw: str, config: dict) -> list[str]:
    available = list(config["angles"])
    value = raw.strip().lower()
    if value == "all":
        return available
    angles = [part.strip() for part in value.split(",") if part.strip()]
    if not angles:
        raise SystemExit("No angles given.")
    for angle in angles:
        if angle not in available:
            raise SystemExit(
                f"Unknown angle {angle!r}. Choose from: {', '.join(available)}"
            )
    return angles


def parse_selection(raw: str, available: list[str], label: str) -> list[str]:
    value = raw.strip().lower()
    if value == "all":
        return list(available)
    lookup = {name.lower(): name for name in available}
    selected = [part.strip() for part in value.split(",") if part.strip()]
    if not selected:
        raise SystemExit(f"No {label} given.")
    result = []
    for item in selected:
        if item not in lookup:
            raise SystemExit(
                f"Unknown {label} {item!r}. Choose from: {', '.join(available)}"
            )
        if lookup[item] not in result:
            result.append(lookup[item])
    return result


def reset_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _set_input(node, names, value) -> bool:
    if isinstance(names, str):
        names = (names,)
    for name in names:
        socket = node.inputs.get(name)
        if socket is not None:
            socket.default_value = value
            return True
    return False


def _enable_nodes(datablock) -> None:
    if hasattr(datablock, "use_nodes"):
        try:
            datablock.use_nodes = True
            return
        except Exception:
            pass
    if getattr(datablock, "node_tree", None) is None:
        datablock.use_nodes = True


def set_world(color: tuple[float, float, float], strength: float) -> None:
    scene = bpy.context.scene
    world = bpy.data.worlds.new("RenderWorld")
    _enable_nodes(world)
    background = world.node_tree.nodes.get("Background")
    if background is None:
        background = world.node_tree.nodes.new("ShaderNodeBackground")
        output = world.node_tree.nodes.get("World Output") or world.node_tree.nodes.new(
            "ShaderNodeOutputWorld"
        )
        world.node_tree.links.new(background.outputs["Background"], output.inputs["Surface"])
    background.inputs["Color"].default_value = (*color, 1.0)
    background.inputs["Strength"].default_value = strength
    scene.world = world


def make_material(
    name: str,
    color: tuple[float, float, float],
    roughness: float,
    metallic: float = 0.0,
    emission: tuple[float, float, float] | None = None,
    emission_strength: float = 0.0,
    bump: bool = False,
    bump_scale: float = 900.0,
    bump_strength: float = 0.12,
):
    mat = bpy.data.materials.new(name)
    _enable_nodes(mat)
    tree = mat.node_tree
    bsdf = tree.nodes.get("Principled BSDF")
    if bsdf is None:
        raise RuntimeError("Principled BSDF node unavailable")
    _set_input(bsdf, "Base Color", (*color, 1.0))
    _set_input(bsdf, "Roughness", roughness)
    _set_input(bsdf, "Metallic", metallic)
    if emission is not None:
        _set_input(bsdf, ("Emission Color", "Emission"), (*emission, 1.0))
        _set_input(bsdf, "Emission Strength", emission_strength)
    if bump:
        coords = tree.nodes.new("ShaderNodeTexCoord")
        noise = tree.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.6
        bump_node = tree.nodes.new("ShaderNodeBump")
        bump_node.inputs["Strength"].default_value = bump_strength
        bump_node.inputs["Distance"].default_value = 0.001
        tree.links.new(coords.outputs["Object"], noise.inputs["Vector"])
        tree.links.new(noise.outputs["Fac"], bump_node.inputs["Height"])
        tree.links.new(bump_node.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def material_from_spec(name: str, spec: dict):
    color = hex_color(spec.get("color", "#b0b0b0"))
    emission = spec.get("emission")
    bump = spec.get("bump") or {}
    return make_material(
        name,
        color,
        roughness=float(spec.get("roughness", 0.5)),
        metallic=float(spec.get("metallic", 0.0)),
        emission=hex_color(emission) if emission else None,
        emission_strength=float(spec.get("emission_strength", 0.0)),
        bump=bool(bump),
        bump_scale=float(bump.get("scale", 900.0)),
        bump_strength=float(bump.get("strength", 0.12)),
    )


def product_material(style_name: str, style_spec: dict, color_hex: str | None):
    spec = dict(style_spec.get("product") or {})
    if color_hex:
        spec["color"] = color_hex
    return material_from_spec(f"Product_{style_name}", spec)


def import_stl(path: Path, material):
    before = set(bpy.data.objects)
    try:
        bpy.ops.wm.stl_import(
            filepath=str(path), global_scale=0.001, use_mesh_validate=True
        )
    except AttributeError:
        bpy.ops.import_mesh.stl(
            filepath=str(path), global_scale=0.001, use_mesh_validate=True
        )
    new_objects = [obj for obj in bpy.data.objects if obj not in before]
    meshes = [obj for obj in new_objects if obj.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"Failed to import any mesh from {path}")
    obj = meshes[0]
    for extra in new_objects:
        if extra is not obj:
            bpy.data.objects.remove(extra, do_unlink=True)

    obj.data.materials.clear()
    obj.data.materials.append(material)

    for other in bpy.context.view_layer.objects:
        other.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    for operator_name in ("shade_auto_smooth", "shade_smooth_by_angle", "shade_smooth"):
        operator = getattr(bpy.ops.object, operator_name, None)
        if operator is None:
            continue
        try:
            if operator_name == "shade_smooth":
                operator()
            else:
                operator(angle=math.radians(32.0))
            break
        except Exception:
            continue
    return obj


def bbox_world(obj) -> tuple[Vector, Vector]:
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    min_v = Vector(
        (
            min(c.x for c in corners),
            min(c.y for c in corners),
            min(c.z for c in corners),
        )
    )
    max_v = Vector(
        (
            max(c.x for c in corners),
            max(c.y for c in corners),
            max(c.z for c in corners),
        )
    )
    return min_v, max_v


def normalize_and_place(obj, size_m: float, lift: float, center_xy: bool = True) -> None:
    min_v, max_v = bbox_world(obj)
    dims = max_v - min_v
    largest = max(dims.x, dims.y, dims.z)
    if largest <= 0:
        raise RuntimeError("Imported mesh has zero size")
    scale = size_m / largest
    obj.scale = tuple(component * scale for component in obj.scale)
    bpy.context.view_layer.update()

    min_v, max_v = bbox_world(obj)
    center = (min_v + max_v) * 0.5
    offset = Vector((0.0, 0.0, lift - min_v.z))
    if center_xy:
        offset.x = -center.x
        offset.y = -center.y
    obj.location = obj.location + offset
    bpy.context.view_layer.update()


def add_plane(name: str, size_x: float, size_y: float, location, material, rotation=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=location, rotation=rotation)
    plane = bpy.context.active_object
    plane.name = name
    plane.scale = (size_x, size_y, 1.0)
    plane.data.materials.append(material)
    return plane


def add_box(name: str, size, location, material, bevel: float = 0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    box = bpy.context.active_object
    box.name = name
    box.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        modifier = box.modifiers.new("Bevel", "BEVEL")
        modifier.width = bevel
        modifier.segments = 2
    box.data.materials.append(material)
    return box


def add_area_light(name: str, location, target, energy: float, size: float, color=(1.0, 1.0, 1.0)):
    light_data = bpy.data.lights.new(name, type="AREA")
    light_data.energy = energy
    light_data.size = size
    light_data.color = color
    light_object = bpy.data.objects.new(name, light_data)
    bpy.context.collection.objects.link(light_object)
    light_object.location = location
    direction = Vector(target) - Vector(location)
    light_object.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return light_object


def target_and_radius(obj, target: Vector) -> float:
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return max((corner - target).length for corner in corners)


def scale_vector(values, s: float) -> tuple[float, ...]:
    return tuple(float(v) * s for v in values)


def rotation_from_spec(spec) -> tuple[float, float, float]:
    values = spec or (0.0, 0.0, 0.0)
    return tuple(math.radians(float(v)) for v in values)


def build_environment(environment: dict, s: float, target: Vector) -> None:
    world = environment.get("world") or {}
    if world:
        set_world(
            hex_color(world.get("color", "#ffffff")),
            float(world.get("strength", 1.0)),
        )

    floor = environment.get("floor")
    if floor:
        floor_mat = material_from_spec("Floor", floor)
        size = float(floor.get("size", 30.0)) * s
        add_plane("Floor", size, size, (0.0, 0.0, float(floor.get("z", 0.0)) * s), floor_mat)

    for index, spec in enumerate(environment.get("objects") or []):
        name = spec.get("name", f"Object{index + 1}")
        material = material_from_spec(f"Mat_{name}", spec.get("material") or {})
        kind = str(spec.get("type", "box")).lower()
        location = scale_vector(spec.get("location", (0.0, 0.0, 0.0)), s)
        if kind == "plane":
            size = spec.get("size", (1.0, 1.0))
            add_plane(
                name,
                float(size[0]) * s,
                float(size[1]) * s,
                location,
                material,
                rotation=rotation_from_spec(spec.get("rotation")),
            )
        elif kind == "box":
            size = spec.get("size", (1.0, 1.0, 1.0))
            box = add_box(
                name,
                scale_vector(size, s),
                location,
                material,
                bevel=float(spec.get("bevel", 0.0)) * s,
            )
            rotation = spec.get("rotation")
            if rotation:
                box.rotation_euler = rotation_from_spec(rotation)
        else:
            raise SystemExit(f"Unsupported object type {kind!r} for {name!r}; use plane or box")

    for spec in environment.get("lights") or []:
        add_area_light(
            spec.get("name", "Light"),
            scale_vector(spec.get("location", (0.0, 0.0, 2.0)), s),
            target,
            float(spec.get("energy", 10.0)),
            float(spec.get("size", 1.0)) * s,
            hex_color(spec.get("color", "#ffffff")),
        )


def place_camera(
    scene,
    config: dict,
    settings: dict,
    target: Vector,
    radius: float,
    angle: str,
    width: int,
    height: int,
) -> None:
    direction = Vector(config["angles"][angle]["direction"]).normalized()
    camera_spec = settings.get("camera") or {}
    lens = float(camera_spec.get("lens_mm", 58.0))
    sensor_width = float(camera_spec.get("sensor_mm", 36.0))

    half_h = math.atan((sensor_width * 0.5) / lens)
    if width >= height:
        half_v = math.atan(((sensor_width / (width / height)) * 0.5) / lens)
    else:
        half_v = math.atan((sensor_width * 0.5) / lens)
        half_h = math.atan(((sensor_width * (width / height)) * 0.5) / lens)
    half_fov = min(half_h, half_v)

    margin = float(camera_spec.get("margin", 1.2))
    distance = (radius / math.sin(half_fov)) * margin

    camera_data = bpy.data.cameras.new("Camera")
    camera_data.lens = lens
    camera_data.sensor_width = sensor_width
    camera_data.sensor_fit = "AUTO"
    camera = bpy.data.objects.new("Camera", camera_data)
    bpy.context.collection.objects.link(camera)
    camera.location = Vector(target) + direction * distance
    look_direction = Vector(target) - camera.location
    camera.rotation_euler = look_direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera

    if camera_spec.get("dof"):
        camera_data.dof.use_dof = True
        camera_data.dof.focus_distance = distance
        camera_data.dof.aperture_fstop = float(camera_spec.get("fstop", 5.6))


def configure_render(scene, args, engine: str) -> None:
    scene.render.engine = engine
    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.height
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.fps = 24

    if engine == "CYCLES":
        cycles = scene.cycles
        cycles.samples = args.samples
        cycles.use_adaptive_sampling = True
        cycles.use_denoising = True
        try:
            cycles.denoiser = "OPENIMAGEDENOISE"
        except Exception:
            pass
        cycles.max_bounces = 6
        cycles.diffuse_bounces = 3
        cycles.glossy_bounces = 3
        cycles.transmission_bounces = 2
        cycles.transparent_max_bounces = 4
        cycles.device = "CPU"
        if args.device.upper() == "GPU":
            try:
                preferences = bpy.context.preferences.addons["cycles"].preferences
                for device_type in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
                    try:
                        preferences.compute_device_type = device_type
                    except Exception:
                        continue
                    preferences.refresh_devices()
                    devices = [d for d in preferences.devices if d.type == device_type]
                    if devices:
                        for device in preferences.devices:
                            device.use = device.type == device_type
                        cycles.device = "GPU"
                        break
            except Exception:
                cycles.device = "CPU"
                print("Warning: GPU rendering unavailable, falling back to CPU", flush=True)
    elif "EEVEE" in engine:
        try:
            scene.eevee.taa_render_samples = max(16, args.samples)
        except Exception:
            pass

    for transform in ("AgX", "Filmic", "Standard"):
        try:
            scene.view_settings.view_transform = transform
            break
        except Exception:
            continue
    for look in (
        f"{scene.view_settings.view_transform} - Medium High Contrast",
        "Medium High Contrast",
        "None",
    ):
        try:
            scene.view_settings.look = look
            break
        except Exception:
            continue
    scene.view_settings.exposure = 0.0
    print(f"view={scene.view_settings.view_transform} look={scene.view_settings.look}", flush=True)


def resolve_engine(requested: str) -> str:
    value = requested.strip().upper()
    if value == "EEVEE":
        value = "BLENDER_EEVEE"
    if value.startswith("BLENDER_EEVEE"):
        candidates = ["BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"]
    else:
        candidates = [value]
    for candidate in candidates:
        try:
            bpy.context.scene.render.engine = candidate
            return candidate
        except TypeError:
            continue
    raise SystemExit(f"Blender render engine {requested!r} is not available in this build")


def render_one(
    model_name: str,
    stl_path: Path,
    config: dict,
    settings: dict,
    style_name: str,
    scene_name: str,
    angle: str,
    args,
    engine: str,
    output_root: Path,
) -> Path:
    output_path = (
        output_root
        / model_name
        / stl_path.stem
        / f"{style_name}-{scene_name}"
        / f"{angle}.png"
    )
    if args.skip_existing and output_path.is_file() and output_path.stat().st_size > 0:
        print(f"skip   {output_path}", flush=True)
        return output_path

    reset_scene()
    scene = bpy.context.scene
    configure_render(scene, args, engine)

    material = product_material(
        style_name, config["styles"][style_name], args.color
    )
    obj = import_stl(stl_path, material)

    s = args.model_size_m
    lift = float((settings.get("model") or {}).get("lift", 0.0)) * s
    normalize_and_place(obj, size_m=s, lift=lift)

    min_v, max_v = bbox_world(obj)
    target = (min_v + max_v) * 0.5
    radius = target_and_radius(obj, target)

    build_environment(settings.get("environment") or {}, s, target)
    place_camera(scene, config, settings, target, radius, angle, args.width, args.height)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(output_path)
    print(
        f"render {output_path} ({style_name}/{scene_name}/{angle}, "
        f"{args.width}x{args.height}, {args.samples} samples, {engine})",
        flush=True,
    )
    bpy.ops.render.render(write_still=True)
    return output_path


def build_parser(config: dict) -> argparse.ArgumentParser:
    defaults = config.get("defaults") or {}
    styles = list(config["styles"])
    scenes = list(config["scenes"])
    angles = list(config["angles"])
    default_width, default_height = defaults.get("resolution", [1600, 1600])
    default_angles = defaults.get("angles") or angles[:1]

    parser = argparse.ArgumentParser(
        prog="scripts/render.py",
        description=(
            "Render marketing images for repository models with Blender. "
            "Pass options after '--' when invoking Blender. Scenes, styles and "
            "angles are defined in render/scenes.yaml."
        ),
    )
    parser.add_argument(
        "--model",
        action="append",
        help=(
            "Model folder name or path to an .stl file. Repeat for multiple "
            "models. Defaults to every top-level folder containing STL files."
        ),
    )
    parser.add_argument(
        "--stl",
        action="append",
        help="Only render STL files matching this filename or stem. Repeatable.",
    )
    parser.add_argument(
        "--style",
        default="clean" if "clean" in styles else styles[0],
        help=(
            "Material/lighting style name or comma-separated names, or 'all'. "
            f"Available: {', '.join(styles)}."
        ),
    )
    parser.add_argument(
        "--scene",
        default="floating" if "floating" in scenes else scenes[0],
        help=(
            "Scene setup name or comma-separated names, or 'all'. "
            f"Available: {', '.join(scenes)}."
        ),
    )
    parser.add_argument(
        "--angles",
        default=",".join(default_angles),
        help=(
            "Comma-separated camera angles or 'all'. "
            f"Available: {', '.join(angles)} (default: {','.join(default_angles)})."
        ),
    )
    parser.add_argument(
        "--scenes-file",
        default=str(DEFAULT_SCENES_FILE),
        help="YAML file defining angles, styles and scenes (default: render/scenes.yaml).",
    )
    parser.add_argument(
        "--output",
        default=defaults.get("output", DEFAULT_OUTPUT),
        help="Output directory, relative to the repository root (default: renders).",
    )
    parser.add_argument(
        "--width", type=int, default=int(default_width), help="Image width in pixels."
    )
    parser.add_argument(
        "--height", type=int, default=int(default_height), help="Image height in pixels."
    )
    parser.add_argument(
        "--samples",
        type=int,
        default=int(defaults.get("samples", 96)),
        help="Render samples.",
    )
    parser.add_argument(
        "--engine",
        default=str(defaults.get("engine", DEFAULT_ENGINE)),
        help="Blender engine: CYCLES, EEVEE or BLENDER_WORKBENCH (default: CYCLES).",
    )
    parser.add_argument(
        "--device",
        default="CPU",
        choices=("CPU", "GPU", "cpu", "gpu"),
        help="Cycles compute device (default: CPU).",
    )
    parser.add_argument(
        "--model-size-m",
        type=float,
        default=float(defaults.get("model_size_m", DEFAULT_MODEL_SIZE_M)),
        help=(
            "Normalized largest model dimension in metres; scene coordinates "
            f"scale with it (default: {defaults.get('model_size_m', DEFAULT_MODEL_SIZE_M)})."
        ),
    )
    parser.add_argument(
        "--color",
        help=(
            "Override product colour as an sRGB hex value, e.g. '#c05621'. "
            "Defaults come from the style's product material in scenes.yaml."
        ),
    )
    parser.add_argument(
        "--skip-existing",
        action="store_true",
        help="Skip renders whose output PNG already exists.",
    )
    parser.add_argument(
        "--list-models",
        action="store_true",
        help="List discovered models and STL files, then exit.",
    )
    parser.add_argument(
        "--list-scenes",
        action="store_true",
        help="List scenes, styles and angles defined in the scenes file, then exit.",
    )
    return parser


def parse_args(argv: list[str], config: dict) -> argparse.Namespace:
    parser = build_parser(config)
    args = parser.parse_args(argv)
    if args.width < 16 or args.height < 16:
        parser.error("--width and --height must be at least 16 pixels")
    if args.samples < 1:
        parser.error("--samples must be at least 1")
    if args.model_size_m <= 0:
        parser.error("--model-size-m must be greater than 0")
    if args.color:
        try:
            hex_color(args.color)
        except ValueError as exc:
            parser.error(str(exc))
    parse_selection(args.style, list(config["styles"]), "style")
    parse_selection(args.scene, list(config["scenes"]), "scene")
    parse_angles(args.angles, config)
    return args


def list_scenes(config: dict) -> None:
    print("Scenes:")
    for name, scene in config["scenes"].items():
        description = scene.get("description", "")
        print(f"  {name}: {description}".rstrip(": "))
    print("Styles:")
    for name, style in config["styles"].items():
        description = style.get("description", "")
        print(f"  {name}: {description}".rstrip(": "))
    print("Angles:")
    for name, angle in config["angles"].items():
        direction = ", ".join(str(v) for v in angle.get("direction", ()))
        print(f"  {name}: direction [{direction}]")


def main(argv: list[str]) -> int:
    scenes_path = DEFAULT_SCENES_FILE
    for index, item in enumerate(argv):
        if item == "--scenes-file" and index + 1 < len(argv):
            scenes_path = Path(argv[index + 1])
        elif item.startswith("--scenes-file="):
            scenes_path = Path(item.split("=", 1)[1])
    if not scenes_path.is_absolute():
        scenes_path = REPO_ROOT / scenes_path
    config = load_scenes(scenes_path)
    args = parse_args(argv, config)

    models = discover_models(REPO_ROOT)

    if args.list_models:
        if not models:
            print("No models found.")
            return 1
        for model_name, stls in models.items():
            print(f"{model_name}:")
            for stl in stls:
                print(f"  {stl.name}")
        return 0

    if args.list_scenes:
        list_scenes(config)
        return 0

    targets = resolve_stl_targets(models, args.model, args.stl)
    styles = parse_selection(args.style, list(config["styles"]), "style")
    scenes = parse_selection(args.scene, list(config["scenes"]), "scene")
    angles = parse_angles(args.angles, config)

    output_root = Path(args.output)
    if not output_root.is_absolute():
        output_root = REPO_ROOT / output_root

    engine = resolve_engine(args.engine)
    print(
        f"Rendering {len(targets)} STL file(s) x {len(styles)} style(s) x "
        f"{len(scenes)} scene(s) x {len(angles)} angle(s) to {output_root}",
        flush=True,
    )

    rendered: list[Path] = []
    for model_name, stl_path in targets:
        for style_name in styles:
            for scene_name in scenes:
                settings = scene_settings(config, scene_name, style_name)
                for angle in angles:
                    rendered.append(
                        render_one(
                            model_name,
                            stl_path,
                            config,
                            settings,
                            style_name,
                            scene_name,
                            angle,
                            args,
                            engine,
                            output_root,
                        )
                    )
    print(f"Done: {len(rendered)} image(s) in {output_root}", flush=True)
    return 0


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    try:
        raise SystemExit(main(argv))
    except KeyboardInterrupt:
        raise SystemExit(130)
