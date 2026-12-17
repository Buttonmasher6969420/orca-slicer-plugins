# OrcaSlicer plugins: quick reference

Read this file first. Open the full docs only when you need a detail.

Full copies in this folder:
- `plugin_development.md`: main developer guide (plugin anatomy, API, errors, C++ types)
- `plugin_system.md`: loader, catalog, lifecycle, presets, security overview
- `slicing_pipeline.md`: `orca.slicing` API (geometry steps, G-code seam)
- `registry.md`: `orca` module, registration, permissions
- `plugin_types_user_guide.md`: what each plugin type does for users

## Where plugins live

- `data_dir()/orca_plugins/<plugin_folder>/` holds one plugin per subfolder.
- Each plugin folder holds exactly one entry file: a single `.py` or a `.whl`.
- Folders starting with `.` or `__` are ignored.
- Editing a plugin needs a reload or an app restart. Instances are captured at load time.

## Minimal single-file plugin

```python
# /// script
# requires-python = ">=3.12"
# dependencies = []
#
# [tool.orcaslicer.plugin]
# name = "My Plugin"
# description = "One line."
# author = "Name"
# version = "1.0.0"
# ///
import orca

class MyScript(orca.script.ScriptPluginCapabilityBase):
    def get_name(self):
        return "My Script"

    def execute(self):
        return orca.ExecutionResult.success("done")

@orca.plugin
class MyPlugin(orca.base):
    def register_capabilities(self):
        orca.register_capability(MyScript)
```

Metadata rules: `name`, `description`, `version` recommended. `author` optional. Dependencies go in the
root `dependencies = [...]` (installed with bundled `uv`). Do not declare a `type`; types come from the
capabilities registered.

## Capability types

| Base class | Runs | Thread | Notes |
| --- | --- | --- | --- |
| `orca.script.ScriptPluginCapabilityBase` | Plugins dialog > Run | UI thread | `execute(self)`; host model is read-only; slow code freezes UI |
| `orca.slicing.SlicingPipelineCapabilityBase` | slicing steps and G-code export | slicing worker | `execute(self, ctx)`; experimental; no UI calls |
| `orca.pages.PagesPluginCapabilityBase` | adds a main-window tab | UI | `get_ui(self) -> str` |
| `orca.printer_agent.PrinterAgentBase` | printer connection | UI or job threads | experimental |
| `orca.resource_texture...` / `resource_printer_asset...` | resource packs | - | wheels only |

Every capability needs `get_name()`. Names must be unique within the plugin and must not contain `;`.

## Post-processing (G-code) capability

Use `SlicingPipelineCapabilityBase`, check `ctx.step`, and edit `ctx.gcode_path` in place:

```python
class Stamp(orca.slicing.SlicingPipelineCapabilityBase):
    def get_name(self):
        return "Stamp"

    def execute(self, ctx):
        if ctx.step != orca.slicing.Step.psGCodePostProcess:
            return orca.ExecutionResult.success()
        with open(ctx.gcode_path, "a", encoding="utf-8") as f:
            f.write("\n; stamped\n")
        return orca.ExecutionResult.success("ok")
```

Context fields: `step`, `print`, `object`, `gcode_path`, `host`, `output_name`, `orca_version`,
`config_value(key)`, `cancelled()`. At `psGCodePostProcess`, `print` and `object` are `None`.
Geometry steps: `posSlice`, `posPerimeters`, `posPrepareInfill`, `posInfill`, `posIroning`,
`posContouring`, `posSupportMaterial`, `posSimplifyPath`, `psWipeTower`, `psSkirtBrim`.

## Host model access (read-only)

```python
model = orca.host.model()          # orca.host.plater(), orca.host.preset_bundle()
for obj in model.objects():        # ModelObject
    for vol in obj.volumes():      # ModelVolume
        mesh = vol.mesh()          # TriangleMesh
        mesh.triangle_count(); mesh.vertex(i); mesh.bounding_box()
        vol.name; obj.instance(0).matrix()
```

- `vertices()`, `triangles()`, `face_normals()`, and `matrix()` need numpy: `dependencies = ["numpy"]`.
- The docs say "nothing here mutates the model".

## Dialogs and UI (not from slicing threads)

- `orca.host.ui.message(text, title=, buttons="ok|ok_cancel|yes_no|yes_no_cancel", icon=)` returns a string.
- `orca.host.ui.show_dialog(html=, title=, width=, height=)` returns the `orca.submit()` payload or None.
- `orca.host.ui.create_window(...)` / `create_dock_panel(...)` return handles with `post()` and `close()`.
- `orca.host.ui.create_progress_dialog(...)` is a context manager with `update(v)` and `pulse()`.
- `orca.host.ui.push_notification(level, text)` shows a 3D-view notice.
- Never import your own GUI toolkit (PyQt, wx, tkinter).

## Permissions

```python
orca.request_permissions(fs_read=[...], fs_readwrite=[...], network_http=[...],
                         process=[...], threading=False)
```

Called inside `register_capabilities()`. Shows one combined Yes/No prompt; "No" aborts the load.
Undeclared file, network, process, or thread access prompts on first use. Paths with `secret`,
`cert`, or `conf` in the name are blocked outright. Files in `data_dir()` and the current G-code
file's folder need no prompt.

## Config

- `get_default_config()` returns a dict. `get_config()` returns a JSON string.
- `save_config(json_string)` returns bool. `has_config_ui()` and `get_config_ui()` for custom HTML.

## Errors

- Return `ExecutionResult.failure(orca.PluginResult.RecoverableError, "reason")` for expected problems.
- Raise only for bugs. Tracebacks go to `data_dir()/log/python_*.log`.
- Dialog titles: "Script Plugin Failed" for exceptions. Load errors show in the plugin's details/Diagnostics.

## Rules that break loads

- Exactly one `@orca.plugin` class per file, and it must subclass `orca.base`.
- Every class passed to `register_capability` must subclass a capability base.
- A capability not passed to `register_capability` is invisible.
- Duplicate `(type, name)` pairs are rejected.

## Stacking objects (the question that started this)

- Post-processing only sees G-code. It can't move or copy objects.
- Script plugins get a read-only host model. The docs say nothing mutates the model.
- Slicing-pipeline plugins may mutate the live slicing graph during geometry steps, according to one
  sentence in the docs. No setter API is documented, and the capability is experimental.
  Check the C++ bindings in `src/slic3r/plugin/pluginTypes/slicingPipeline/` before relying on this.
- Otherwise, stacking needs a C++ change to OrcaSlicer, or an external STL script run before slicing.
  The external route is `stack_stl.py` in the parent folder.

## Community sharing

- A plugin is a folder with one entry file. Sharing one means sharing that folder (for example in a GitHub repo).
- The Orca forum sharing rules were not found. Check before posting.
