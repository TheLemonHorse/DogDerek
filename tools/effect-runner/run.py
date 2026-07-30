#!/usr/bin/env python3

import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path


VALID_STAGES = {
    "cell",
    "glyph",
    "screen",
}


def load_toml(path: Path) -> dict:
    with path.open("rb") as f:
        return tomllib.load(f)


def build_parameters(manifest: dict, overrides: dict) -> dict:
    resolved = {}

    definitions = {
        item["id"]: item
        for item in manifest.get("parameter", [])
    }

    # Reject unknown parameters in the chain.
    for name in overrides:
        if name not in definitions:
            raise ValueError(
                f"{manifest['id']}: unknown parameter '{name}'"
            )

    for name, definition in definitions.items():
        if "default" not in definition:
            raise ValueError(
                f"{manifest['id']}: parameter '{name}' has no default"
            )

        value = overrides.get(name, definition["default"])
        param_type = definition.get("type")

        if param_type == "float":
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                raise ValueError(
                    f"{manifest['id']}.{name} must be a number"
                )
            value = float(value)

        elif param_type == "int":
            if not isinstance(value, int) or isinstance(value, bool):
                raise ValueError(
                    f"{manifest['id']}.{name} must be an integer"
                )

        elif param_type == "bool":
            if not isinstance(value, bool):
                raise ValueError(
                    f"{manifest['id']}.{name} must be true or false"
                )

        else:
            raise ValueError(
                f"{manifest['id']}.{name}: unsupported type '{param_type}'"
            )

        minimum = definition.get("min")
        maximum = definition.get("max")

        if minimum is not None and value < minimum:
            raise ValueError(
                f"{manifest['id']}.{name} = {value} "
                f"is below minimum {minimum}"
            )

        if maximum is not None and value > maximum:
            raise ValueError(
                f"{manifest['id']}.{name} = {value} "
                f"is above maximum {maximum}"
            )

        resolved[name] = value

    return resolved


def glsl_value(value):
    if isinstance(value, bool):
        return "true" if value else "false"

    if isinstance(value, float):
        # GLSL prefers 2.0 rather than bare 2 in places where
        # we're expecting a floating-point value.
        text = repr(value)

        if "." not in text and "e" not in text.lower():
            text += ".0"

        return text

    return str(value)


def render_shader(shader_path: Path, parameters: dict) -> str:
    source = shader_path.read_text()

    for name, value in parameters.items():
        placeholder = "{{" + name + "}}"

        source = source.replace(
            placeholder,
            glsl_value(value),
        )

    if "{{" in source or "}}" in source:
        raise ValueError(
            f"Unresolved parameter placeholder in {shader_path}"
        )

    return source

def render_render_pass_shader(
    shader_path: Path,
    parameters: dict,
    render_pass_definition: dict,
) -> str:
    source = render_shader(shader_path, parameters)

    input_name = render_pass_definition.get("input", "previous")
    source_name = render_pass_definition.get("source", "original")

    valid_inputs = {
        "previous",
        "original",
    }

    if input_name not in valid_inputs:
        raise ValueError(
            f"{shader_path}: unsupported render_pass input '{input_name}'"
        )

    if source_name not in valid_inputs:
        raise ValueError(
            f"{shader_path}: unsupported render_pass source '{source_name}'"
        )

    channel_for = {
        "previous": "iChannel0",
        "original": "iChannel1",
    }

    preamble = (
        f"#define EFFECT_INPUT {channel_for[input_name]}\n"
        f"#define EFFECT_SOURCE {channel_for[source_name]}\n"
    )

    return preamble + source

def main():
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <chain.toml>")
        sys.exit(1)

    project = Path(__file__).resolve().parents[2]
    chain_path = Path(sys.argv[1]).resolve()

    chain = load_toml(chain_path)

    effects = chain.get("effect")

    if not isinstance(effects, list):
        raise ValueError(
            f"{chain_path}: expected one or more [[effect]] entries"
        )

    ghostty = project / "zig-out/bin/ghostty"

    if not ghostty.exists():
        raise FileNotFoundError(
            f"Ghostty executable not found: {ghostty}"
        )

    command = [
        str(ghostty),
        "--custom-shader-animation=always",
    ]

    print("Loading effect chain:")

    with tempfile.TemporaryDirectory(
        prefix="ghostty-effects-"
    ) as temp_dir:

        temp_dir = Path(temp_dir)

        for index, item in enumerate(effects):
            effect_id = item["id"]

            if not item.get("enabled", True):
                print(f"  ○ {effect_id} (disabled)")
                continue

            effect_dir = project / "effects" / effect_id
            manifest_path = effect_dir / "effect.toml"

            if not manifest_path.exists():
                raise FileNotFoundError(
                    f"Effect manifest not found: {manifest_path}"
                )

            manifest = load_toml(manifest_path)

            if manifest.get("id") != effect_id:
                raise ValueError(
                    f"Effect ID mismatch: chain requested "
                    f"'{effect_id}', manifest says "
                    f"'{manifest.get('id')}'"
                )

            stage = manifest.get("stage")

            if stage not in VALID_STAGES:
                raise ValueError(
                    f"{effect_id}: invalid stage '{stage}'"
                )

            overrides = item.get("parameters", {})

            if not isinstance(overrides, dict):
                raise ValueError(
                    f"{effect_id}: parameters must be a TOML table"
                )

            parameters = build_parameters(
                manifest,
                overrides,
            )

            print(f"  → {manifest['name']} [{stage}]")

            for definition in manifest.get("parameter", []):
                name = definition["id"]
                value = parameters[name]

                marker = (
                    "override"
                    if name in overrides
                    else "default"
                )

                print(
                    f"      {name} = {value} ({marker})"
                )

            #
            # SCREEN EFFECTS
            #
            # These currently use Ghostty's existing custom-shader
            # post-processing chain.
            #
            if stage == "screen":
                render_passes = manifest.get("render_pass")
                shader_name = manifest.get("shader")

                if render_passes is not None and shader_name is not None:
                    raise ValueError(
                        f"{effect_id}: use either 'shader' or '[[render_pass]]', "
                        f"not both"
                    )

                if render_passes is None:
                    if not shader_name:
                        raise ValueError(
                            f"{effect_id}: screen effect has no shader "
                            f"or [[render_pass]] entry"
                        )

                    render_passes = [
                        {
                            "shader": shader_name,
                        }
                    ]

                if not isinstance(render_passes, list) or not render_passes:
                    raise ValueError(
                        f"{effect_id}: 'render_pass' must be one or more "
                        f"[[render_pass]] tables"
                    )

                for render_pass_index, render_pass_definition in enumerate(
                    render_passes
                ):
                    if not isinstance(render_pass_definition, dict):
                        raise ValueError(
                            f"{effect_id}: render_pass "
                            f"{render_pass_index + 1} must be a TOML table"
                        )

                    render_pass_shader_name = render_pass_definition.get(
                        "shader"
                    )

                    if not render_pass_shader_name:
                        raise ValueError(
                            f"{effect_id}: render_pass "
                            f"{render_pass_index + 1} has no shader entry"
                        )

                    shader_path = effect_dir / render_pass_shader_name

                    if not shader_path.exists():
                        raise FileNotFoundError(
                            f"Shader not found: {shader_path}"
                        )

                    shader_source = render_render_pass_shader(
                        shader_path,
                        parameters,
                        render_pass_definition,
                    )

                    generated_shader = temp_dir / (
                        f"{index:02d}-{effect_id}-"
                        f"{render_pass_index:02d}.glsl"
                    )

                    generated_shader.write_text(shader_source)

                    command.append(
                        f"--custom-shader={generated_shader}"
                    )

                    if len(render_passes) > 1:
                        print(
                            f"      render_pass "
                            f"{render_pass_index + 1}: "
                            f"{render_pass_shader_name}"
                        )
            #
            # GLYPH EFFECTS
            #
            # Glyph effects are implemented inside Ghostty's glyph
            # rendering pipeline rather than as custom screen shaders.
            #
            elif stage == "glyph":
                if effect_id == "glyph-scanlines":
                    command.append(
                        f"--effect-glyph-scanline-period="
                        f"{parameters['period']}"
                    )
                    command.append(
                        f"--effect-glyph-scanline-strength="
                        f"{parameters['strength']}"
                    )
                else:
                    raise ValueError(
                        f"{effect_id}: glyph effect has no runtime binding"
                    )

            #
            # CELL EFFECTS
            #
            # Reserved for later.
            #
            elif stage == "cell":
                pass

        print("\nLaunching Ghostty...")

        subprocess.run(
            command,
            check=True,
        )


if __name__ == "__main__":
    main()
