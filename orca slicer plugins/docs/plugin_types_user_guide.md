# Plugin Types (user guide)

Source: https://www.orcaslicer.com/wiki/plugins/plugins_types.html
(saved copy, scraped 2026-12-17)

A plugin can provide one or more features. Expand a plugin row to see its plugin capabilities.

## Script

Script plugins are run manually from the Plugins window.

1. Open **File** > **Plugins**.
2. Expand the plugin.
3. Find the script feature.
4. Click the **Run** button.

## Slicing Pipeline

Mode: `Advanced`.
Variable: `slicing_pipeline_plugin`.
Type: `Text list`.
CLI Example: `--slicing-pipeline-plugin=value`.

Slicing-pipeline plugins run at selected points in the slicing workflow. They can inspect or modify
the live slicing graph, or edit the exported G-code at the post-processing step. This capability is
experimental and intended for plugin developers and testers.

The plugin's capability appears in the appropriate plugin setting or workflow when it is enabled.
The `psGCodePostProcess` step runs after the classic post-processing scripts and receives the
working G-code path; geometry steps receive the active slicing context instead.

Warning: slicing-pipeline plugins can change generated geometry or G-code. Review and test plugins
from sources you trust before using them for a print.

## Pages

Page plugins add their own tab to the main window, after OrcaSlicer's built-in tabs. The tab
appears while the plugin feature is activated and disappears when it is deactivated.

If many page plugins are activated, set how many tabs are shown side by side in **Preferences** >
**General** > **Plugins** > **Visible plugin pages** (1 to 10, default 5).

## Resource Textures

Height-map image packs. Installed as wheels (`.whl`) only.

## Resource Printer Assets

Bed models (`.stl`) and bed textures (`.png`, `.svg`) for the 3D view, offered in the Bed Shape
dialog as "From asset pack...". Installed as wheels (`.whl`) only.

## Plugin Configuration

Select a plugin, open the **Config** tab, and select one of its capabilities. Edit the JSON
configuration and click **Save**. **Restore defaults** removes the saved configuration for that
capability and uses the plugin's default configuration.

When a preset uses a plugin capability, its configuration can also be overridden for that preset.

## Speed Dial

The Speed Dial allows quick access to installed plugins.

## Printer Connection

Printer connection plugins add printer communication features. The Printer Agent workflow is still
WIP. For non-Bambu printers, print jobs go through a printer connection plugin only when
**Preferences** > **Developer** > **Experimental Features** > **Use printer agents instead of print
hosts** is enabled (off by default).
