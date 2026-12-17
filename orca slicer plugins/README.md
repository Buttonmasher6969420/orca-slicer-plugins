# Orca slicer plugins

Scripts for stacking copies of a model with a breakaway spacer between them.

## 1. Stack the model (`stack_stl.py`)

```bash
python3 stack_stl.py model.stl stacked.stl --copies 3 --gap 0.4
```

- Makes `--copies` copies of the model, one on top of the other.
- Puts a `--gap` mm thick spacer plate between each pair. The plate covers the model's full bounding box.
- Writes `stacked.stl` (open this in OrcaSlicer) and `stacked.stl.json`.
- Prints the spacer Z ranges you need for step 2.

## 2. Pause for filament changes (`insert_filament_change.py`)

In OrcaSlicer, go to Printer settings, then Advanced, then Post-processing scripts, and add one line:

```bash
python3 "/full/path/to/orca slicer plugins/insert_filament_change.py" --spacer 5.0:5.4 --spacer 10.4:10.8
```

Use the spacer values that `stack_stl.py` printed. The script adds an `M600` pause:
- before the spacer starts, so you can switch to the breakaway filament
- before the next copy starts, so you can switch back

## Workflow

1. Slice the stacked model in OrcaSlicer, with the post-processing line above in place.
2. Print the spacer in a filament that bonds weakly to your main filament. Test the bond with a small sample first, because the right pair depends on the materials.
3. At each pause, change the filament and resume.

## Notes and limits

- Untested on a real printer. Check that your printer supports `M600`, or pass `--command` with the right pause command.
- The spacer is the full bounding box, so it's larger than needed. Shrink it in CAD if you want a smaller breakaway pad.
- Use spacer Z values from the same `stack_stl.py` run as the G-code you slice. If you change the model or gap, run the script again.
