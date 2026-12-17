#!/usr/bin/env python3
"""OrcaSlicer post-processing script: pause for filament changes around each spacer.

Adds one pause (M600 by default) before the first layer above each spacer's
bottom Z (so the spacer prints in the breakaway filament), and one before the
first layer above its top Z (so the next copy prints in the normal filament).

Usage in OrcaSlicer (Printer settings > Advanced > Post-processing scripts),
one line, using the spacer values printed by stack_stl.py:

  python3 "/full/path/to/insert_filament_change.py" --spacer 10.0:10.4 --spacer 20.4:20.8

OrcaSlicer appends the G-code file path as the last argument.
Test with your printer's filament change macro first: M600 is standard
Marlin, but Bambu/Klipper setups may need a different command (--command).
"""
import argparse
import re
import sys

EPS = 1e-3
Z_RE = re.compile(r"^;Z:(-?\d+(?:\.\d+)?)")


def parse_spacer(text):
    try:
        lo, hi = (float(v) for v in text.split(":"))
    except ValueError:
        raise argparse.ArgumentTypeError(f"spacer must look like 10.0:10.4, got {text!r}")
    if hi <= lo:
        raise argparse.ArgumentTypeError(f"spacer top must be above bottom: {text!r}")
    return lo, hi


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--spacer", action="append", type=parse_spacer, default=[], required=True,
                    help="spacer Z range as bottom:top (repeat for each spacer)")
    ap.add_argument("--command", default="M600", help="pause command to insert (default M600)")
    ap.add_argument("gcode", help="G-code file (passed by OrcaSlicer)")
    args = ap.parse_args()

    with open(args.gcode, "r", encoding="utf-8", errors="replace") as f:
        lines = f.read().split("\n")

    # Find where each layer starts: the ";Z:" marker, or the ";LAYER_CHANGE" line just before it.
    layers = []  # (insert_index, z)
    for i, line in enumerate(lines):
        m = Z_RE.match(line)
        if m:
            idx = i - 1 if i > 0 and lines[i - 1].startswith(";LAYER_CHANGE") else i
            layers.append((idx, float(m.group(1))))
    if not layers:
        sys.exit("No ';Z:' layer markers found; is this G-code from OrcaSlicer?")

    # One pause before the first layer above each target Z.
    targets = []
    for lo, hi in args.spacer:
        targets += [lo, hi]
    inserts = []
    for t in targets:
        for idx, z in layers:
            if z > t + EPS:
                inserts.append((idx, z, t))
                break
        else:
            print(f"warning: no layer above Z {t}; that pause was skipped", file=sys.stderr)

    # Insert from the bottom of the file upward so earlier indexes stay valid.
    for idx, z, t in sorted(inserts, reverse=True):
        lines[idx:idx] = [f"; filament change: layer {z} above spacer boundary {t}", args.command]
        print(f"inserted {args.command} before layer Z {z} (spacer boundary {t})", file=sys.stderr)

    with open(args.gcode, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


if __name__ == "__main__":
    main()
