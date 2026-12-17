#!/usr/bin/env python3
"""Stack copies of an STL with a thin breakaway spacer plate between each copy.

Usage:
  python3 stack_stl.py model.stl stacked.stl [--copies 2] [--gap 0.4]

Writes stacked.stl (one object you can open in OrcaSlicer) and
stacked.stl.json (spacer Z ranges, used by insert_filament_change.py).

Each spacer is the full bounding box of the model, --gap mm thick, so every
copy rests on a plate. Print the spacer in a different filament so it breaks
away easily. Pure Python, no dependencies.
"""
import argparse
import json
import math
import os
import struct


def read_stl(path):
    with open(path, "rb") as f:
        data = f.read()
    if len(data) >= 84:
        (count,) = struct.unpack("<I", data[80:84])
        if len(data) == 84 + 50 * count:  # binary STL
            tris = []
            for i in range(count):
                v = struct.unpack("<12fH", data[84 + 50 * i : 134 + 50 * i])
                tris.append((v[3:6], v[6:9], v[9:12]))
            return tris
    # ASCII STL
    verts = []
    for line in data.decode("utf-8", "replace").splitlines():
        parts = line.split()
        if len(parts) == 4 and parts[0].lower() == "vertex":
            verts.append(tuple(float(p) for p in parts[1:]))
    if not verts or len(verts) % 3:
        raise ValueError(f"{path} is not a valid STL file")
    return [tuple(verts[i : i + 3]) for i in range(0, len(verts), 3)]


def normal(a, b, c):
    u = [b[i] - a[i] for i in range(3)]
    v = [c[i] - a[i] for i in range(3)]
    n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    length = math.sqrt(sum(x * x for x in n))
    return tuple(x / length for x in n) if length else (0.0, 0.0, 0.0)


def write_stl(path, tris):
    with open(path, "wb") as f:
        f.write(b"stacked by stack_stl.py".ljust(80, b" "))
        f.write(struct.pack("<I", len(tris)))
        for a, b, c in tris:
            f.write(struct.pack("<12fH", *normal(a, b, c), *a, *b, *c, 0))


def box(x0, y0, z0, x1, y1, z1):
    c = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    tris = []
    for a, b, cc, d in faces:
        tris.append((c[a], c[b], c[cc]))
        tris.append((c[a], c[cc], c[d]))
    return tris


def shift(tris, dz):
    return [tuple((p[0], p[1], p[2] + dz) for p in t) for t in tris]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--copies", type=int, default=2, help="number of copies to stack (default 2)")
    ap.add_argument("--gap", type=float, default=0.4, help="spacer thickness in mm (default 0.4)")
    args = ap.parse_args()
    if args.copies < 1:
        ap.error("--copies must be at least 1")
    if args.gap <= 0:
        ap.error("--gap must be greater than 0")

    model = read_stl(args.input)
    xs = [p[0] for t in model for p in t]
    ys = [p[1] for t in model for p in t]
    zs = [p[2] for t in model for p in t]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    z0 = min(zs)
    height = max(zs) - z0
    model = shift(model, -z0)  # sit the model on z = 0

    out, spacers = [], []
    pitch = height + args.gap
    for k in range(args.copies):
        out += shift(model, k * pitch)
        if k < args.copies - 1:
            s0 = (k + 1) * height + k * args.gap
            s1 = s0 + args.gap
            out += box(x0, y0, s0, x1, y1, s1)
            spacers.append({"z0": round(s0, 4), "z1": round(s1, 4)})

    write_stl(args.output, out)
    meta = {
        "copies": args.copies,
        "object_height": round(height, 4),
        "gap": args.gap,
        "spacers": spacers,
    }
    with open(args.output + ".json", "w") as f:
        json.dump(meta, f, indent=2)

    print(f"Wrote {args.output} ({args.copies} copies, {len(spacers)} spacer(s), {len(out)} triangles)")
    for s in spacers:
        print(f"  spacer Z {s['z0']} to {s['z1']}  ->  --spacer {s['z0']}:{s['z1']}")


if __name__ == "__main__":
    main()
