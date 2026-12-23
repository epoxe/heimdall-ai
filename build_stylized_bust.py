"""Author an original stylized Heimdall bust for the offline 3D portrait.

The mesh is generated from primitives in this repository. No third-party
character model is downloaded or redistributed. Runtime playback only loads
the baked NPZ; this script is not required to run HEIMDALL.
"""
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parent / 'heimdall_assets' / 'avatar3d' / 'heimdall_bust.npz'

# Part ids used by the runtime rigger.
BODY, HEAD, JAW, EYE_L, EYE_R, BROW_L, BROW_R, BEARD, HAIR, RING, CUP, HAND, MOUTH = range(13)

SKIN = np.array([0.93, 0.78, 0.64], np.float32)
SKIN_SHADOW = np.array([0.80, 0.62, 0.50], np.float32)
MOUTH_C = np.array([0.18, 0.07, 0.08], np.float32)
LIP = np.array([0.66, 0.38, 0.36], np.float32)
BEARD_C = np.array([0.28, 0.22, 0.18], np.float32)
HAIR_C = np.array([0.20, 0.16, 0.14], np.float32)
ARMOR = np.array([0.12, 0.22, 0.34], np.float32)
ARMOR_DARK = np.array([0.07, 0.13, 0.22], np.float32)
GOLD = np.array([0.83, 0.66, 0.28], np.float32)
EYE_WHITE = np.array([0.93, 0.94, 0.95], np.float32)
IRIS = np.array([0.28, 0.62, 0.78], np.float32)
PUPIL = np.array([0.05, 0.07, 0.09], np.float32)
CUP_C = np.array([0.55, 0.32, 0.18], np.float32)
HAND_C = SKIN * 0.96


def _add(store, positions, colors, faces, part):
    base = len(store['positions'])
    store['positions'].extend(positions)
    store['colors'].extend(colors)
    store['parts'].extend([part] * len(positions))
    store['faces'].extend([[a + base, b + base, c + base] for a, b, c in faces])


def uv_sphere(center, radii, stacks, slices, color, part, paint=None):
    positions, colors, faces = [], [], []
    for i in range(stacks + 1):
        v = i / stacks
        phi = np.pi * v
        for j in range(slices):
            u = j / slices
            theta = 2 * np.pi * u
            x = np.sin(phi) * np.cos(theta)
            y = np.cos(phi)
            z = np.sin(phi) * np.sin(theta)
            p = np.array([center[0] + radii[0] * x, center[1] + radii[1] * y, center[2] + radii[2] * z], np.float32)
            positions.append(p)
            colors.append(paint(p, color) if paint else color)
    for i in range(stacks):
        for j in range(slices):
            a = i * slices + j
            b = i * slices + (j + 1) % slices
            c = (i + 1) * slices + j
            d = (i + 1) * slices + (j + 1) % slices
            if i != 0:
                faces.append([a, c, b])
            if i != stacks - 1:
                faces.append([b, c, d])
    return positions, colors, faces, part


def torus(center, radius, tube, segs, sides, color, part):
    positions, colors, faces = [], [], []
    for i in range(segs):
        u = 2 * np.pi * i / segs
        cu, su = np.cos(u), np.sin(u)
        for j in range(sides):
            v = 2 * np.pi * j / sides
            cv, sv = np.cos(v), np.sin(v)
            x = (radius + tube * cv) * cu
            y = (radius + tube * cv) * su
            z = tube * sv
            positions.append(np.array([center[0] + x, center[1] + y, center[2] + z], np.float32))
            shade = 0.82 + 0.18 * cv
            colors.append(color * shade)
    for i in range(segs):
        for j in range(sides):
            a = i * sides + j
            b = i * sides + (j + 1) % sides
            c = ((i + 1) % segs) * sides + j
            d = ((i + 1) % segs) * sides + (j + 1) % sides
            faces.append([a, c, b])
            faces.append([b, c, d])
    return positions, colors, faces, part


def cylinder(center, radius, height, slices, color, part, axis='y'):
    positions, colors, faces = [], [], []
    for i, y in enumerate((-height / 2, height / 2)):
        for j in range(slices):
            theta = 2 * np.pi * j / slices
            x, z = radius * np.cos(theta), radius * np.sin(theta)
            if axis == 'y':
                p = np.array([center[0] + x, center[1] + y, center[2] + z], np.float32)
            else:
                p = np.array([center[0] + x, center[1] + z, center[2] + y], np.float32)
            positions.append(p)
            colors.append(color)
    for j in range(slices):
        a, b = j, (j + 1) % slices
        c, d = slices + j, slices + (j + 1) % slices
        faces.append([a, c, b])
        faces.append([b, c, d])
    return positions, colors, faces, part


def paint_head(p, base):
    x, y, z = p
    # Front of the face is +Z.
    if z > 0.18 and y < -0.08:
        return BEARD_C
    if z > 0.34 and -0.08 <= y <= 0.10 and abs(x) < 0.16:
        return SKIN
    if y > 0.28 and z < 0.22:
        return HAIR_C
    if z < -0.05 and y > 0.05:
        return HAIR_C
    if y < -0.22:
        return SKIN_SHADOW
    return base


def mouth_delta(positions, parts, kind):
    delta = np.zeros_like(positions)
    for i, (p, part) in enumerate(zip(positions, parts)):
        if part not in (HEAD, JAW, BEARD):
            continue
        x, y, z = p
        if z < 0.22 or y > 0.08 or y < -0.28 or abs(x) > 0.22:
            continue
        lip = max(0.0, 1.0 - abs(y + 0.04) / 0.18) * max(0.0, (z - 0.18) / 0.30)
        if kind == 'A':  # closed pressed lips
            delta[i] = (0, 0.02 * lip, 0.016 * lip)
        elif kind == 'B':  # clenched, slightly open
            delta[i] = (0.016 * np.sign(x) * lip, -0.03 * lip, 0.018 * lip)
        elif kind == 'C':  # open mid
            delta[i] = (0.02 * np.sign(x) * lip, -0.07 * lip, 0.028 * lip)
        elif kind == 'D':  # wide open
            delta[i] = (0.03 * np.sign(x) * lip, -0.13 * lip, 0.024 * lip)
        elif kind == 'E':  # rounded
            delta[i] = (-0.03 * np.sign(x) * lip, -0.065 * lip, 0.045 * lip)
        elif kind == 'F':  # pucker
            delta[i] = (-0.055 * np.sign(x) * lip, -0.035 * lip, 0.07 * lip)
        elif kind == 'G':  # F/V: lower lip up, jaw slightly open
            delta[i] = (0, (0.03 if y < -0.04 else -0.018) * lip, 0.024 * lip)
        elif kind == 'H':  # L: open with a little tongue room
            delta[i] = (0.012 * np.sign(x) * lip, -0.08 * lip, 0.016 * lip)
        elif kind == 'smile':
            delta[i] = (0.045 * np.sign(x) * lip, 0.03 * lip, 0.0)
        elif kind == 'frown':
            delta[i] = (0.016 * np.sign(x) * lip, -0.04 * lip, 0.0)
        elif kind == 'laugh':
            delta[i] = (0.055 * np.sign(x) * lip, -0.11 * lip, 0.028 * lip)
        elif kind == 'yawn':
            delta[i] = (0.02 * np.sign(x) * lip, -0.16 * lip, 0.028 * lip)
        elif kind == 'smirk':
            side = 1.0 if x > 0 else 0.25
            delta[i] = (0.04 * side * lip, 0.028 * side * lip, 0.0)
    return delta.astype(np.float32)


def build():
    store = {'positions': [], 'colors': [], 'faces': [], 'parts': []}
    _add(store, *uv_sphere((0, 0.18, 0.02), (0.46, 0.56, 0.42), 16, 20, SKIN, HEAD, paint_head))
    _add(store, *uv_sphere((0, -0.18, 0.10), (0.28, 0.16, 0.24), 8, 14, BEARD_C, BEARD))
    _add(store, *uv_sphere((0, 0.42, -0.04), (0.50, 0.28, 0.46), 8, 16, HAIR_C, HAIR))
    _add(store, *uv_sphere((-0.16, 0.24, 0.34), (0.09, 0.07, 0.06), 8, 10, EYE_WHITE, EYE_L))
    _add(store, *uv_sphere((0.16, 0.24, 0.34), (0.09, 0.07, 0.06), 8, 10, EYE_WHITE, EYE_R))
    _add(store, *uv_sphere((-0.16, 0.24, 0.39), (0.045, 0.045, 0.03), 6, 8, IRIS, EYE_L))
    _add(store, *uv_sphere((0.16, 0.24, 0.39), (0.045, 0.045, 0.03), 6, 8, IRIS, EYE_R))
    _add(store, *uv_sphere((-0.16, 0.24, 0.415), (0.022, 0.022, 0.016), 5, 6, PUPIL, EYE_L))
    _add(store, *uv_sphere((0.16, 0.24, 0.415), (0.022, 0.022, 0.016), 5, 6, PUPIL, EYE_R))
    _add(store, *uv_sphere((-0.16, 0.34, 0.36), (0.11, 0.025, 0.04), 5, 8, HAIR_C, BROW_L))
    _add(store, *uv_sphere((0.16, 0.34, 0.36), (0.11, 0.025, 0.04), 5, 8, HAIR_C, BROW_R))
    _add(store, *uv_sphere((0, -0.08, 0.40), (0.10, 0.035, 0.04), 6, 10, LIP, JAW))
    _add(store, *uv_sphere((0, -0.09, 0.36), (0.07, 0.02, 0.03), 6, 8, MOUTH_C, MOUTH))
    _add(store, *cylinder((0, -0.42, -0.02), 0.16, 0.28, 14, SKIN_SHADOW, BODY))
    _add(store, *uv_sphere((0, -0.72, -0.06), (0.62, 0.28, 0.34), 8, 16, ARMOR, BODY))
    _add(store, *torus((0, -0.50, 0.02), 0.22, 0.035, 18, 8, GOLD, BODY))
    _add(store, *uv_sphere((0, 0.08, -0.18), (0.58, 0.70, 0.40), 10, 16, ARMOR_DARK, HAIR))
    _add(store, *torus((0, 0.10, -0.22), 0.92, 0.055, 36, 10, GOLD, RING))
    _add(store, *torus((0, 0.10, -0.22), 0.78, 0.018, 28, 8, np.array([0.55, 0.78, 0.95], np.float32), RING))
    _add(store, *cylinder((0.42, -0.55, 0.28), 0.07, 0.16, 10, CUP_C, CUP))
    _add(store, *uv_sphere((0.42, -0.42, 0.28), (0.09, 0.05, 0.09), 6, 8, HAND_C, HAND))

    positions = np.asarray(store['positions'], np.float32)
    colors = np.clip(np.asarray(store['colors'], np.float32), 0, 1)
    faces = np.asarray(store['faces'], np.int32)
    parts = np.asarray(store['parts'], np.int16)
    names = np.array(['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'smile', 'frown', 'laugh', 'yawn', 'smirk'])
    shapes = np.stack([mouth_delta(positions, parts, name) for name in names])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT, positions=positions, colors=colors, faces=faces, parts=parts,
                        shape_names=names, shapes=shapes)
    print(f'Wrote {OUT} verts={len(positions)} tris={len(faces)} shapes={len(names)}')


if __name__ == '__main__':
    build()
