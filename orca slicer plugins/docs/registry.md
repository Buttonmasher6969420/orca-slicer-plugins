# Registry

Source: https://www.orcaslicer.com/wiki/developer_reference/plugin_development/api_reference/registry.html
(saved copy, scraped 2026-12-17)

The embedded plugin API is exposed through a single Python module named `orca`
(`PYBIND11_EMBEDDED_MODULE(orca, ...)` in `PythonPluginBridge.cpp`). It provides the
capability base classes, the package base, result types, and capability registration.

| Symbol | Kind | Members / purpose |
| --- | --- | --- |
| `orca.PluginType` | enum | `PrinterConnection`, `Pages`, `Analysis`, `Importer`, `Exporter`, `Visualization`, `Script`, `SlicingPipeline`, `ResourceTexture`, `ResourcePrinterAsset`, `Unknown` |
| `orca.PluginResult` | enum | `Success`, `Skipped`, `RecoverableError`, `FatalError` |
| `orca.PluginContext` | class | base context, field `orca_version: str` |
| `orca.ExecutionResult` | class | fields `status`, `message`, `data`; factories below |
| `orca.LifecycleEvent` | enum | the application moments passed to `on_lifecycle_event` (see Lifecycle Events page) |
| `orca.LifecycleEvtCode` | enum | `Ok`, `Error`, `Warn` |
| `orca.LifecycleEventContext` | class | the read-only payload of a lifecycle event |
| `orca.PythonPluginBase` | class | the root **capability** base; subclasses must implement `get_name()` |
| `orca.base` | class | the **package** base; subclass it and override `register_capabilities()` |
| `orca.plugin` | decorator | marks the single package class for the file (exactly one per file) |
| `orca.register_capability(cls)` | function | register one capability class; call it inside `register_capabilities()` |
| `orca.request_permissions(...)` | function | declare filesystem, network, process, and thread permissions up front |
| `orca.slicing` | submodule | Slicing Pipeline: `Step`, `SlicingPipelineContext`, `SlicingPipelineCapabilityBase` |
| `orca.script` | submodule | `ScriptPluginCapabilityBase` |
| `orca.pages` | submodule | `PagesPluginCapabilityBase`, a plugin tab in the main window |
| `orca.resource_texture` | submodule | `ResourceTexturePluginCapabilityBase` |
| `orca.resource_printer_asset` | submodule | `ResourcePrinterAssetPluginCapabilityBase` |
| `orca.printer_agent` | submodule | `PrinterAgentBase` and its data types |
| `orca.host` | submodule | read-only host access to the live model, presets, and mesh geometry |
| `orca.host.ui` | submodule | dialogs, progress dialogs, interactive windows, docked panels, notifications |

Every capability inherits the optional hooks `on_load()`, `on_unload()` and
`on_lifecycle_event(event, ctx)` from `orca.PythonPluginBase`, along with these configuration methods:

| Method | Purpose |
| --- | --- |
| `has_config_ui()` | Select a custom HTML editor instead of the host JSON editor. |
| `get_config_ui()` | Return the custom HTML editor page. |
| `get_default_config()` | Return a Python dict used by **Restore defaults**; the Python call returns its JSON string. |
| `get_config()` | Return the effective configuration as a JSON string. |
| `get_config_version()` | Return the version that last saved the configuration. |
| `save_config(config)` | Persist a JSON string for this capability; returns `False` on invalid JSON or write failure. |

## Execution Results

```
orca.ExecutionResult.success(message="", data="")
orca.ExecutionResult.skipped(message="")
orca.ExecutionResult.failure(status, message, data="")   # status is an orca.PluginResult
```

- `status` - an `orca.PluginResult`.
- `message` - human-readable text; this is what surfaces in error/result dialogs.
- `data` - a free-form string whose meaning is defined by the plugin/workflow.

## Registration

Registration has two parts, both resolved at **module import / load time**.

**Capabilities** - each capability is a class that subclasses a typed base and implements
`get_name(self) -> str`. The name must be **unique within the plugin** and **must not contain a `;`**.
That character is reserved as a separator in preset references, and a `;` fails the load.

**The package** - exactly one class per file is decorated with `@orca.plugin` and subclasses
`orca.base`. Its `register_capabilities(self)` method calls `orca.register_capability(Cls)`
once for each capability class you want to expose:

```
@orca.plugin
class SamplePlugin(orca.base):
    def register_capabilities(self):
        orca.register_capability(GCodeBenchmark)
        orca.register_capability(EnvironmentReport)
```

OrcaSlicer instantiates the package class (it must be callable as `SamplePlugin()` with no
arguments), calls `register_capabilities()`, then instantiates each registered capability.

Rules enforced when a plugin loads:

- The `@orca.plugin` class **must** subclass `orca.base`, and there must be **exactly one** per file.
- Each class passed to `orca.register_capability` must subclass a capability base; otherwise it raises `value_error`.
- Every capability must resolve `get_name()`; `(type, name)` must be unique across the plugin.
- A capability class you never pass to `orca.register_capability` is **invisible** to OrcaSlicer.
- If the plugin calls `orca.request_permissions(...)`, the user must accept the combined dialog; declining fails the load.

## Permissions

`orca.request_permissions(...)` declares, from `register_capabilities()`, the access the plugin expects.
All parameters are optional:

```
orca.request_permissions(
    fs_read=[],           # filesystem paths to read
    fs_readwrite=[],      # filesystem paths to read/write
    network_http=[],      # URLs
    network_socket=[],    # socket addresses, as str() renders them
    process=[],           # commands / argv
    threading=False)      # True requests the fixed "thread" target
```

- OrcaSlicer shows **one** combined Yes/No dialog after `register_capabilities()` returns and before any capability instance is created.
- Targets already granted are skipped. Declining the dialog aborts the plugin load.
- An empty string in any list, or calling the function outside plugin discovery, raises `ValueError`.
- A declaration pre-approves only the exact target strings listed; any other access still prompts on first use.

## Capability Names and Types

`get_name()` is required; `get_type()` usually is not. The typed bases already implement `get_type()`,
so a subclass of a typed base does not need to override it. Only a capability that subclasses the root
`orca.PythonPluginBase` directly must set its own `get_type()`.
