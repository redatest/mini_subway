"""
Mini Subway - procedural builder for the heroine (Blender 5.x, headless).

Builds a stylised, rigged and animated character and exports it for Unity and glTF:
  - Art/Characters/Heroine/Heroine.blend         (editable Blender source)
  - Art/Characters/Heroine/Heroine.glb           (glTF 2.0 binary, all animations)
  - Assets/Characters/Heroine/Models/Heroine.fbx (Unity import, all animations as takes)
  - Assets/Characters/Heroine/Textures/T_Heroine_BaseColor.png (2048 atlas)
  - docs/images/heroine_*.png|jpg                (preview renders)

Run (either):
  blender --background --python Tools/heroine/build_heroine.py -- --repo .
  python  Tools/heroine/build_heroine.py --repo .        # with `pip install bpy` (Python 3.13 for bpy 5.x)

Conventions (Blender space): Z up, character faces -Y, character's left side is +X,
metres, ground at Z=0, rest pose = T-pose (required by Unity Humanoid).
Everything is deterministic (fixed random seed).
"""
import argparse
import math
import os
import random
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Quaternion, Vector

# ----------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument("--repo", default=os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
ap.add_argument("--no-render", action="store_true", help="skip preview renders")
ap.add_argument("--samples", type=int, default=32)
ARGS = ap.parse_args(argv)
REPO = os.path.abspath(ARGS.repo)

OUT_ART = os.path.join(REPO, "Art", "Characters", "Heroine")
OUT_UNITY = os.path.join(REPO, "Assets", "Characters", "Heroine")
OUT_DOC = os.path.join(REPO, "docs", "images")
for d in (OUT_ART, os.path.join(OUT_UNITY, "Models"), os.path.join(OUT_UNITY, "Textures"), OUT_DOC):
    os.makedirs(d, exist_ok=True)

random.seed(7)
np.random.seed(7)

TAU = 2.0 * math.pi


def smoothstep(e0, e1, x):
    if e0 == e1:
        return 1.0 if x >= e1 else 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


# ----------------------------------------------------------------------------
# Texture atlas layout (pixels, origin bottom-left = UV space)
# ----------------------------------------------------------------------------
TEX = 2048
R_DRESS = (0, 1024, 1536, 2048)
R_SLEEVE = (1536, 1536, 2048, 2048)
R_LACE = (1536, 1024, 2048, 1280)
R_FACE = (0, 512, 512, 1024)
R_HAIR = (512, 512, 1024, 1024)
R_EYE = (1024, 768, 1280, 1024)
R_SHOE = (1280, 768, 1536, 1024)
PPM = 700.0  # texels per metre for fabric regions (dress + sleeves)

COL = {  # sRGB 0-255
    "skin": (241, 196, 168), "lip": (214, 124, 118), "strap": (238, 228, 214), "brow": (60, 33, 24), "mouth": (156, 72, 70), "sole": (206, 186, 166),
    "belt": (92, 66, 58), "lash": (34, 22, 19), "white": (246, 241, 230), "tie": (214, 158, 170),
    "nose": (226, 168, 140), "button": (226, 214, 196),
    "dress": (146, 110, 100), "dot": (248, 245, 238), "shoe": (158, 124, 112),
}
SWATCH_ORDER = ["skin", "brow", "mouth", "sole", "belt", "lash", "white", "tie", "nose", "button", "lip", "strap"]
SWATCH_SIZE = 64


def swatch_uv(name):
    i = SWATCH_ORDER.index(name)
    x0 = 1024 + (i % 16) * SWATCH_SIZE
    y0 = 512 + (i // 16) * SWATCH_SIZE
    return ((x0 + SWATCH_SIZE / 2) / TEX, (y0 + SWATCH_SIZE / 2) / TEX)


def region_uv(R, u, v, pad=6):
    x0, y0, x1, y1 = R
    return ((x0 + pad + u * (x1 - x0 - 2 * pad)) / TEX, (y0 + pad + v * (y1 - y0 - 2 * pad)) / TEX)


# ----------------------------------------------------------------------------
# Skeleton definition (Unity Humanoid naming -> automatic avatar mapping)
# ----------------------------------------------------------------------------
BONES = {
    # name: (head, tail, parent)
    "Hips": ((0, 0, 0.84), (0, 0, 0.93), None),
    "Spine": ((0, 0, 0.93), (0, 0, 1.02), "Hips"),
    "Chest": ((0, 0, 1.02), (0, 0, 1.10), "Spine"),
    "UpperChest": ((0, 0, 1.10), (0, 0, 1.18), "Chest"),
    "Neck": ((0, 0.003, 1.18), (0, 0.005, 1.29), "UpperChest"),
    "Head": ((0, 0.005, 1.29), (0, 0.005, 1.62), "Neck"),
}
_SIDE = {
    "Shoulder": ((0.025, 0, 1.155), (0.13, 0, 1.155), "UpperChest"),
    "UpperArm": ((0.13, 0, 1.155), (0.36, 0, 1.155), "Shoulder"),
    "LowerArm": ((0.36, 0, 1.155), (0.55, 0, 1.155), "UpperArm"),
    "Hand": ((0.55, 0, 1.155), (0.66, 0, 1.155), "LowerArm"),
    "UpperLeg": ((0.08, 0, 0.82), (0.085, -0.006, 0.44), "Hips"),
    "LowerLeg": ((0.085, -0.006, 0.44), (0.085, 0.0, 0.085), "UpperLeg"),
    "Foot": ((0.085, 0.0, 0.085), (0.085, -0.085, 0.025), "LowerLeg"),
    "Toes": ((0.085, -0.085, 0.025), (0.085, -0.145, 0.025), "Foot"),
}
for side, sx in (("Left", 1), ("Right", -1)):
    for n, (h, t, p) in _SIDE.items():
        par = p if p in BONES or p in ("Hips", "UpperChest") else side + p
        BONES[side + n] = ((sx * h[0], h[1], h[2]), (sx * t[0], t[1], t[2]), par)


def seg_dist(p, a, b):
    a, b = Vector(a), Vector(b)
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
    return (a + ab * t - p).length


def seg_blend(p, names, sigma=0.025, keep=3):
    d = {n: seg_dist(p, BONES[n][0], BONES[n][1]) for n in names}
    dmin = min(d.values())
    w = {n: math.exp(-(dd - dmin) / sigma) for n, dd in d.items()}
    top = sorted(w.items(), key=lambda kv: -kv[1])[:keep]
    s = sum(v for _, v in top)
    return {n: v / s for n, v in top if v / s > 0.01}


def mix_weights(a, b, t):
    out = {}
    for n, v in a.items():
        out[n] = out.get(n, 0) + v * (1 - t)
    for n, v in b.items():
        out[n] = out.get(n, 0) + v * t
    return out


# ----------------------------------------------------------------------------
# Geometry helpers
# ----------------------------------------------------------------------------
class Part:
    """A mesh piece: vertices, faces, per-corner UVs, weight function, solidify option."""

    def __init__(self, name, weight_fn, solidify=0.0, smooth=True):
        self.name, self.weight_fn, self.solidify, self.smooth = name, weight_fn, solidify, smooth
        self.verts, self.faces, self.uvs = [], [], []

    def add_vert(self, p):
        self.verts.append(Vector(p))
        return len(self.verts) - 1

    def add_face(self, idx, uvs):
        self.faces.append(tuple(idx))
        self.uvs.append(tuple(uvs))


PARTS = []


def grid_part(part, rows, uvf, closed=True, cap_start=None, cap_end=None, face_mask=None):
    """rows: list of rings (list of points). uvf(i, j, fi, fj) -> uv for corner (i, j) of face (fi, fj).
    j index may equal len(ring) for closed rings (wrap column). cap_* = (point, uv) or None."""
    n = len(rows[0])
    base = len(part.verts)
    for ring in rows:
        for p in ring:
            part.add_vert(p)
    cols = n if closed else n - 1
    for i in range(len(rows) - 1):
        for j in range(cols):
            if face_mask and not face_mask(i, j):
                continue
            j1 = (j + 1) % n
            a, b = base + i * n + j, base + i * n + j1
            c, d = base + (i + 1) * n + j1, base + (i + 1) * n + j
            part.add_face((a, b, c, d), (uvf(i, j, i, j), uvf(i, j + 1, i, j), uvf(i + 1, j + 1, i, j), uvf(i + 1, j, i, j)))
    if cap_start:
        c = part.add_vert(cap_start[0])
        for j in range(cols):
            j1 = (j + 1) % n
            part.add_face((c, base + j1, base + j), (cap_start[1], uvf(0, j + 1, 0, j), uvf(0, j, 0, j)))
    if cap_end:
        c = part.add_vert(cap_end[0])
        last = base + (len(rows) - 1) * n
        for j in range(cols):
            j1 = (j + 1) % n
            part.add_face((c, last + j, last + j1), (cap_end[1], uvf(len(rows) - 1, j, len(rows) - 2, j), uvf(len(rows) - 1, j + 1, len(rows) - 2, j)))
    return part


def catmull(points, samples):
    pts = [Vector(p) for p in points]
    if len(pts) == 2:
        return [pts[0].lerp(pts[1], k / samples) for k in range(samples + 1)]
    ext = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out = []
    segs = len(pts) - 1
    per = max(2, samples // segs)
    for s in range(segs):
        p0, p1, p2, p3 = ext[s], ext[s + 1], ext[s + 2], ext[s + 3]
        for k in range(per):
            t = k / per
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(pts[-1])
    return out


def interp_list(vals, n_out):
    xs = np.linspace(0, 1, len(vals))
    return [float(x) for x in np.interp(np.linspace(0, 1, n_out), xs, vals)]


def tube(part, points, radii, sections=10, samples=24, uv_mode=("swatch", "skin"), flat=1.0,
         up_hint=None, normals=None, caps=True, twist=0.0):
    """Tapered tube along a Catmull-Rom path. flat<1 flattens along the 'normal' axis."""
    path = catmull(points, samples)
    m = len(path)
    rr = interp_list(radii, m)
    tangents = []
    for i in range(m):
        t = (path[min(i + 1, m - 1)] - path[max(i - 1, 0)]).normalized()
        tangents.append(t)
    # frames
    if normals is not None:
        nrm = [Vector(nv) for nv in catmull(normals, samples)][:m]
        while len(nrm) < m:
            nrm.append(nrm[-1])
    else:
        hint = Vector(up_hint) if up_hint else Vector((0, 0, 1))
        if abs(hint.dot(tangents[0])) > 0.95:
            hint = Vector((1, 0, 0))
        nrm = []
        n0 = (hint - tangents[0] * hint.dot(tangents[0])).normalized()
        for i in range(m):
            if i > 0:
                n0 = n0 - tangents[i] * n0.dot(tangents[i])
                n0.normalize()
            nrm.append(n0.copy())
    rows = []
    lengths = [0.0]
    for i in range(1, m):
        lengths.append(lengths[-1] + (path[i] - path[i - 1]).length)
    total = lengths[-1] or 1.0
    for i in range(m):
        t = tangents[i]
        n = (nrm[i] - t * nrm[i].dot(t)).normalized()
        b = t.cross(n)
        ring = []
        for j in range(sections):
            a = TAU * j / sections + twist * lengths[i] / total
            ring.append(path[i] + rr[i] * (math.cos(a) * b + flat * math.sin(a) * n))
        rows.append(ring)

    def uvf(i, j, fi, fj):
        kind = uv_mode[0]
        if kind == "swatch":
            return swatch_uv(uv_mode[1])
        if kind == "region":  # u around, v along
            return region_uv(uv_mode[1], j / sections, lengths[i] / total)
        raise ValueError(kind)

    cs = (path[0], uvf(0, 0, 0, 0)) if caps else None
    ce = (path[-1], uvf(m - 1, 0, 0, 0)) if caps else None
    return grid_part(part, rows, uvf, closed=True, cap_start=cs, cap_end=ce)


def ellipsoid(part, center, radii, axes=None, rings=10, sections=14, uv_fn=None, deform=None):
    """Ellipsoid with local axes (x, y, z unit vectors). uv_fn(local_unit_vec) -> uv."""
    c = Vector(center)
    ax = [Vector(a).normalized() for a in (axes or ((1, 0, 0), (0, 1, 0), (0, 0, 1)))]
    rows, locs = [], []
    for i in range(1, rings):
        lat = -math.pi / 2 + math.pi * i / rings
        ring, lring = [], []
        for j in range(sections):
            lon = TAU * j / sections
            d = Vector((math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)))
            if deform:
                d = deform(d)
            p = c + ax[0] * d.x * radii[0] + ax[1] * d.y * radii[1] + ax[2] * d.z * radii[2]
            ring.append(p)
            lring.append(d)
        rows.append(ring)
        locs.append(lring)

    def uvf(i, j, fi, fj):
        if uv_fn is None:
            return swatch_uv("skin")
        return uv_fn(locs[i][j % sections])

    bot = c - ax[2] * radii[2]
    top = c + ax[2] * radii[2]
    return grid_part(part, rows, uvf, closed=True,
                     cap_start=(bot, uv_fn(Vector((0, 0, -1))) if uv_fn else swatch_uv("skin")),
                     cap_end=(top, uv_fn(Vector((0, 0, 1))) if uv_fn else swatch_uv("skin")))


# Toddler proportions: everything is modelled on an adult-like layout, then the legs and
# pelvis band (z 0.10..0.84) are compressed. Applied identically to vertices and bones.
LEG_K = 0.75
Z_ANKLE, Z_HIP = 0.10, 0.84


def body_remap(v):
    v = Vector(v)
    if v.z > Z_HIP:
        v.z -= (Z_HIP - Z_ANKLE) * (1 - LEG_K)
    elif v.z > Z_ANKLE:
        v.z = Z_ANKLE + (v.z - Z_ANKLE) * LEG_K
    return v


def rigid(bone):
    return lambda p: {bone: 1.0}


# ----------------------------------------------------------------------------
# HEAD (analytic shape so features can be placed on its surface)
# ----------------------------------------------------------------------------
HC = Vector((0, 0.0, 1.420))
HR = (0.165, 0.148, 0.158, 0.178)  # x, y-front, y-back, z


def head_point(lat_d, lon_d, s=1.0):
    lat, lon = math.radians(lat_d), math.radians(lon_d)
    d = Vector((math.cos(lat) * math.sin(lon), -math.cos(lat) * math.cos(lon), math.sin(lat)))
    chin = 1.0 - 0.13 * (max(0.0, -d.z) ** 2)  # soft toddler jaw
    chin *= 1.0 + 0.05 * math.exp(-((d.z + 0.35) / 0.25) ** 2) * max(0.0, -d.y)  # full cheeks
    x = d.x * HR[0] * chin
    y = d.y * (HR[1] if d.y < 0 else HR[2])
    if d.y < 0 and d.z < -0.3:  # soften chin forward
        y *= 1.0 - 0.10 * (-(d.z) - 0.3)
    z = d.z * HR[3]
    if d.z > 0.2:  # fuller cranium
        x *= 1.0 + 0.04 * (d.z - 0.2)
        y *= 1.0 + 0.05 * (d.z - 0.2)
    return HC + Vector((x, y, z)) * s


def head_normal(lat_d, lon_d):
    e = 0.5
    p = head_point(lat_d, lon_d)
    a = head_point(lat_d, lon_d + e) - p
    b = head_point(lat_d + e, lon_d) - p
    n = a.cross(b).normalized()
    if n.dot(p - HC) < 0:
        n = -n
    return n


def face_uv(p):
    return region_uv(R_FACE, (p.x + 0.17) / 0.34, (p.z - 1.265) / 0.36)


def build_head():
    part = Part("Head", rigid("Head"))
    lats = [-90 + 180 * i / 22 for i in range(1, 22)]
    lons = [-180 + 360 * j / 32 for j in range(32)]
    rows = [[head_point(la, lo) for lo in lons] for la in lats]

    def uvf(i, j, fi, fj):
        # front-facing faces use the painted face region (blush), the others plain skin
        lo = lons[fj % 32] + 360 / 64
        if abs(lo) < 80 and lats[min(fi, len(lats) - 1)] > -75:
            return face_uv(rows[i][j % 32])
        return swatch_uv("skin")

    grid_part(part, rows, uvf, closed=True, cap_start=(head_point(-90, 0), swatch_uv("skin")),
              cap_end=(head_point(90, 0), swatch_uv("skin")))
    PARTS.append(part)

    # ears
    ear = Part("Ears", rigid("Head"))
    for s in (1, -1):
        c = head_point(-4, s * 93, 0.97)
        ellipsoid(ear, c, (0.017, 0.028, 0.040), rings=8, sections=10, uv_fn=lambda d: swatch_uv("skin"))
    PARTS.append(ear)

    # nose
    nose = Part("Nose", rigid("Head"))
    c = head_point(-9, 0, 0.975)
    ellipsoid(nose, c, (0.012, 0.012, 0.014), rings=8, sections=12, uv_fn=lambda d: swatch_uv("nose"))
    PARTS.append(nose)

    # eyes (textured ellipsoids)
    eyes = Part("Eyes", rigid("Head"))
    lashes = Part("Lashes", rigid("Head"))
    for s in (1, -1):
        lat, lon = -3.0, s * 22.0
        n = head_normal(lat, lon)
        right = Vector((1, 0, 0))
        right = (right - n * right.dot(n)).normalized()
        up = n.cross(right).normalized()
        if up.z < 0:
            up = -up
        right = up.cross(n).normalized()
        rx, ry, rz = 0.032, 0.042, 0.012
        c = head_point(lat, lon) - n * 0.0055

        def euv(d):
            return region_uv(R_EYE, 0.5 + 0.5 * d.x, 0.5 + 0.5 * d.z)

        ellipsoid(eyes, c, (rx, rz, ry), axes=(right, -n, up), rings=12, sections=16,
                  uv_fn=lambda d: euv(Vector((d.x, d.y, d.z))))
        # upper lash line wrapping the top of the eye, with a flick on the outer corner
        pts, nrm = [], []
        for k in range(9):
            a = math.radians(196 - 212 * k / 8)
            lp = c + right * (math.cos(a) * rx * 1.06) + up * (math.sin(a) * ry * 1.02 + 0.003) + n * 0.009
            pts.append(lp)
            nrm.append(n)
        outer = right * s  # outer corner direction (away from nose)
        if s > 0:
            pts.append(pts[-1] + outer * 0.010 + up * 0.007)
        else:
            pts.insert(0, pts[0] + outer * 0.010 + up * 0.007)
        nrm.append(n)
        tube(lashes, pts, [0.0010, 0.0028, 0.0034, 0.0034, 0.0032, 0.0032, 0.0032, 0.0030, 0.0022, 0.0008],
             sections=5, samples=14, uv_mode=("swatch", "lash"), flat=0.55, normals=nrm)
        # eyebrow
        bp, bn = [], []
        for k in range(5):
            lo = s * (8 + 28 * k / 4)
            la = 15.5 + 3.0 * math.sin(math.pi * k / 4) - 1.2 * k / 4
            bp.append(head_point(la, lo, 1.0) + head_normal(la, lo) * 0.004)
            bn.append(head_normal(la, lo))
        tube(lashes, bp, [0.0015, 0.0030, 0.0030, 0.0024, 0.0010], sections=5, samples=8,
             uv_mode=("swatch", "brow"), flat=0.5, normals=bn)
    PARTS.append(eyes)
    PARTS.append(lashes)

    # smile
    mouth = Part("Mouth", rigid("Head"))
    mp, mn = [], []
    for k in range(7):
        t = -1 + 2 * k / 6
        lo, la = 7.5 * t, -24.2 + 1.2 * (t * t)
        mp.append(head_point(la, lo) + head_normal(la, lo) * 0.002)
        mn.append(head_normal(la, lo))
    tube(mouth, mp, [0.0010, 0.0020, 0.0026, 0.0028, 0.0026, 0.0020, 0.0010], sections=6, samples=18,
         uv_mode=("swatch", "mouth"), flat=0.6, normals=mn)
    for la, rad, sc in ((-21.8, (0.015, 0.0055, 0.0045), 0.985), (-26.6, (0.013, 0.0065, 0.0050), 0.985)):
        n = head_normal(la, 0)
        ellipsoid(mouth, head_point(la, 0, sc), rad, axes=(Vector((1, 0, 0)), -n, n.cross(Vector((1, 0, 0)))),
                  rings=6, sections=12, uv_fn=lambda d: swatch_uv("lip"))
    PARTS.append(mouth)


# ----------------------------------------------------------------------------
# HAIR: curly cap pulled back (ears visible), high curly bun + scrunchie, curly wisps
# ----------------------------------------------------------------------------
HAIRLINE = [(-180, -60), (-140, -44), (-112, -6), (-96, 10), (-76, 12), (-62, 26), (-44, 35), (-20, 37), (0, 34),
            (20, 37), (44, 35), (62, 26), (76, 12), (96, 10), (112, -6), (140, -44), (180, -60)]


def hairline_lat(lon):
    xs = [a for a, _ in HAIRLINE]
    ys = [b for _, b in HAIRLINE]
    return float(np.interp(lon, xs, ys))


BUN_LAT, BUN_LON = 52.0, 176.0


def curl_noise(la, lo):
    a, b = math.radians(la), math.radians(lo)
    return (math.sin(b * 15 + 3.0 * math.sin(a * 5.0)) * math.sin(a * 11 + 2.0 * math.cos(b * 7.0))
            + 0.5 * math.sin(b * 31 + a * 17))


def helix(part, start, axis, length, radius, turns, thick, uv=("region", R_HAIR)):
    axis = Vector(axis).normalized()
    u = axis.cross(Vector((0, 0, 1)))
    if u.length < 1e-3:
        u = axis.cross(Vector((1, 0, 0)))
    u.normalize()
    v = axis.cross(u)
    pts = []
    n = max(8, int(turns * 10))
    for k in range(n + 1):
        t = k / n
        a = TAU * turns * t
        r = radius * (0.35 + 0.65 * min(1.0, t * 3))
        pts.append(Vector(start) + axis * length * t + (u * math.cos(a) + v * math.sin(a)) * r)
    tube(part, pts, [thick * 0.8, thick, thick, thick * 0.85, thick * 0.3], sections=5, samples=n * 2,
         uv_mode=uv)


def build_hair():
    cap = Part("HairCap", rigid("Head"), solidify=0.005)
    nlon, nt = 44, 12
    lons = [-180 + 360 * j / nlon for j in range(nlon)]
    rows = []
    for i in range(nt):
        t = i / nt
        ring = []
        for lo in lons:
            la = lerp(hairline_lat(lo), 89.0, t)
            sc = 0.996 + 0.070 * smoothstep(0.0, 0.55, t) + 0.022 * smoothstep(0.4, 1.0, t)
            sc += 0.008 * curl_noise(la, lo) * smoothstep(0.04, 0.25, t)
            ring.append(head_point(la, lo, sc))
        rows.append(ring)

    def uvf(i, j, fi, fj):
        return region_uv(R_HAIR, (j / nlon) % 1.0001, i / nt)

    grid_part(cap, rows, uvf, closed=True, cap_end=(head_point(90, 0, 1.105), region_uv(R_HAIR, 0.5, 1.0)))
    PARTS.append(cap)

    strands = Part("HairStrands", rigid("Head"))
    rng0 = random.Random(5)
    for lo in range(-66, 67, 9):
        lo2 = lo + rng0.uniform(-3, 3)
        la0 = hairline_lat(lo2) + 2.0
        path = [(la0, lo2), (la0 + 12, lo2 * 0.85), (la0 + 28, lo2 * 0.6), (min(80, la0 + 46), lo2 * 0.3)]
        pts = [head_point(la, lo_, 1.004 + 0.058 * smoothstep(0, 1, k / 3)) for k, (la, lo_) in enumerate(path)]
        nrm = [head_normal(la, lo_) for la, lo_ in path]
        w = rng0.uniform(0.014, 0.020)
        tube(strands, pts, [w * 0.15, w * 0.8, w * 0.9, w * 0.4], sections=6, samples=10,
             uv_mode=("region", R_HAIR), flat=0.30, normals=nrm)
    PARTS.append(strands)

    # high curly bun: core + clustered curls + a few springy curls on top
    bun = Part("HairBun", rigid("Head"))
    n_bun = head_normal(BUN_LAT, BUN_LON)
    base = head_point(BUN_LAT, BUN_LON, 1.08)
    core = base + n_bun * 0.050

    def huv(d):
        return region_uv(R_HAIR, math.atan2(d.y, d.x) / TAU + 0.5, 0.5 + 0.5 * d.z)

    ellipsoid(bun, core, (0.062, 0.058, 0.054), rings=10, sections=16, uv_fn=huv)
    rng = random.Random(11)
    t1 = n_bun.cross(Vector((1, 0, 0))).normalized()
    t2 = n_bun.cross(t1).normalized()
    for k in range(16):
        a = TAU * k / 16 + rng.uniform(-0.2, 0.2)
        el = rng.uniform(-0.15, 0.95)
        d = (t1 * math.cos(a) + t2 * math.sin(a)) * math.cos(el) + n_bun * math.sin(el)
        r = rng.uniform(0.024, 0.036)
        ellipsoid(bun, core + d * 0.052, (r, r * 0.9, r * 0.85), axes=(d.cross(n_bun).normalized() if d.cross(n_bun).length > 1e-3 else t1, n_bun, d),
                  rings=7, sections=10, uv_fn=huv)
    for k in range(5):
        a = TAU * k / 5 + 0.4
        d = (t1 * math.cos(a) + t2 * math.sin(a)) * 0.55 + n_bun * 0.85
        helix(bun, core + d * 0.06, d, 0.035, 0.008, 1.6, 0.0045)
    PARTS.append(bun)

    # scrunchie (gathered pink fabric ring) at the base of the bun
    tie = Part("HairTie", rigid("Head"))
    centre = base + n_bun * 0.010
    rows = []
    for i in range(24):
        u = TAU * i / 24
        radial = t1 * math.cos(u) + t2 * math.sin(u)
        minor = 0.014 * (1 + 0.28 * math.sin(7 * u))
        cen = centre + radial * 0.050
        rows.append([cen + (radial * math.cos(TAU * j / 8) + n_bun * math.sin(TAU * j / 8)) * minor for j in range(8)])
    rows.append(rows[0])
    grid_part(tie, rows, lambda i, j, fi, fj: swatch_uv("tie"), closed=True)
    PARTS.append(tie)

    # curly wisps: one long ringlet in front of each ear, baby curls on the hairline and nape
    wisps = Part("HairCurls", rigid("Head"))
    for s in (1, -1):
        st = head_point(20, s * 84, 1.04)
        helix(wisps, st, (s * 0.25, -0.30, -1.0), 0.11, 0.011, 3.0, 0.0050)
        st = head_point(24, s * 70, 1.05)
        helix(wisps, st, (s * 0.2, -0.6, -1.0), 0.05, 0.008, 1.8, 0.0040)
        for lo, ln in ((9 if s > 0 else 22, 0.022), (41 if s > 0 else 33, 0.016)):
            la = hairline_lat(s * lo)
            st = head_point(la + 2, s * lo, 1.02)
            helix(wisps, st, head_normal(la, s * lo) * 0.5 + Vector((s * 0.3, 0, -0.7)), ln, 0.005, 1.2, 0.0028)
        for lo in (150, 168):
            la = hairline_lat(s * lo)
            st = head_point(la + 2, s * lo, 1.04)
            helix(wisps, st, (s * 0.2, 0.3, -1.0), 0.04, 0.008, 1.8, 0.0040)
    PARTS.append(wisps)


# ----------------------------------------------------------------------------
# BODY: neck, arms, hands, legs (torso is fully covered by the dress)
# ----------------------------------------------------------------------------
def build_body():
    neck = Part("Neck", lambda p: seg_blend(p, ["UpperChest", "Neck", "Head"], sigma=0.02))
    tube(neck, [(0, 0.0, 1.12), (0, 0.005, 1.22), (0, 0.012, 1.31)], [0.050, 0.048, 0.050], sections=14, samples=10)
    PARTS.append(neck)
    for side, s in (("Left", 1), ("Right", -1)):
        arm = Part(side + "Arm", lambda p, side=side: seg_blend(
            p, [side + "Shoulder", side + "UpperArm", side + "LowerArm", side + "Hand"], sigma=0.022))
        xs = [0.11, 0.20, 0.30, 0.36, 0.42, 0.50, 0.555]
        rs = [0.052, 0.050, 0.044, 0.040, 0.041, 0.035, 0.031]
        tube(arm, [(s * x, 0, 1.155) for x in xs], rs, sections=12, samples=24)
        PARTS.append(arm)
        hand = Part(side + "HandMesh", lambda p, side=side: seg_blend(p, [side + "LowerArm", side + "Hand"], sigma=0.01))
        ellipsoid(hand, (s * 0.585, 0, 1.153), (0.040, 0.037, 0.020), rings=8, sections=12)
        ellipsoid(hand, (s * 0.630, -0.002, 1.150), (0.032, 0.034, 0.016), rings=8, sections=12)
        tube(hand, [(s * 0.572, -0.022, 1.156), (s * 0.594, -0.044, 1.154), (s * 0.612, -0.054, 1.152)],
             [0.012, 0.011, 0.008], sections=8, samples=8)
        PARTS.append(hand)
        leg = Part(side + "Leg", lambda p, side=side: seg_blend(
            p, ["Hips", side + "UpperLeg", side + "LowerLeg", side + "Foot"], sigma=0.025))
        pts = [(s * 0.075, 0, 0.87), (s * 0.082, -0.003, 0.64), (s * 0.085, -0.008, 0.44),
               (s * 0.085, 0.004, 0.32), (s * 0.085, 0.0, 0.12), (s * 0.085, 0.0, 0.055)]
        tube(leg, pts, [0.074, 0.068, 0.054, 0.062, 0.041, 0.037], sections=12, samples=20)
        PARTS.append(leg)


# ----------------------------------------------------------------------------
# SHOES (Mary Jane style, matching taupe)
# ----------------------------------------------------------------------------
def build_shoes():
    for side, s in (("Left", 1), ("Right", -1)):
        def wf(p, side=side):
            t = smoothstep(-0.06, -0.11, p.y)
            return {side + "Foot": 1 - t, side + "Toes": t} if t > 0.01 else {side + "Foot": 1.0}

        shoe = Part(side + "Shoe", wf)
        n_len, n_sec = 18, 16
        rows = []
        y_heel, y_toe = 0.062, -0.152
        for i in range(n_len + 1):
            t = i / n_len
            y = lerp(y_heel, y_toe, t)
            end = max(0.0, 1 - abs(2 * t - 1) ** 6) ** 0.5
            w = (0.040 + 0.010 * math.sin(math.pi * min(1, t * 1.25))) * end + 0.002
            top = lerp(0.082, 0.052, smoothstep(0.35, 1.0, t)) * (0.35 + 0.65 * end)
            bottom = 0.014
            mid = (top + bottom) / 2
            h = (top - bottom) / 2
            ring = []
            for j in range(n_sec):
                a = TAU * j / n_sec
                ca, sa = math.cos(a), math.sin(a)
                x = w * math.copysign(abs(ca) ** 0.8, ca)
                z = mid + h * math.copysign(abs(sa) ** (0.7 if sa < 0 else 1.0), sa)
                ring.append(Vector((s * 0.085 + x, y, z)))
            rows.append(ring)

        def uvf(i, j, fi, fj):
            p = rows[i][j % n_sec]
            return region_uv(R_SHOE, (p.y - y_heel) / (y_toe - y_heel), (p.z - 0.0) / 0.09)

        grid_part(shoe, rows, uvf, closed=True,
                  cap_start=(Vector((s * 0.085, y_heel, 0.045)), region_uv(R_SHOE, 0.0, 0.5)),
                  cap_end=(Vector((s * 0.085, y_toe, 0.035)), region_uv(R_SHOE, 1.0, 0.4)))
        PARTS.append(shoe)

        sole = Part(side + "Sole", wf)
        rows = []
        for i in range(n_len + 1):
            t = i / n_len
            y = lerp(y_heel + 0.004, y_toe - 0.004, t)
            end = max(0.0, 1 - abs(2 * t - 1) ** 6) ** 0.5
            w = (0.043 + 0.010 * math.sin(math.pi * min(1, t * 1.25))) * end + 0.002
            ring = []
            for j in range(12):
                a = TAU * j / 12
                ring.append(Vector((s * 0.085 + w * math.cos(a), y, 0.010 + 0.010 * math.sin(a))))
            rows.append(ring)
        grid_part(sole, rows, lambda i, j, fi, fj: swatch_uv("sole"), closed=True,
                  cap_start=(Vector((s * 0.085, y_heel + 0.004, 0.01)), swatch_uv("sole")),
                  cap_end=(Vector((s * 0.085, y_toe - 0.004, 0.01)), swatch_uv("sole")))
        PARTS.append(sole)

        strap = Part(side + "Strap", rigid(side + "Foot"))
        pts = []
        for k in range(7):
            a = math.radians(-20 + 220 * k / 6)
            pts.append(Vector((s * 0.085 + math.cos(a) * 0.047, -0.012 + 0.004 * math.sin(a), 0.045 + math.sin(a) * 0.040)))
        tube(strap, pts, [0.0075] * 7, sections=6, samples=14, uv_mode=("swatch", "strap"), flat=0.5,
             up_hint=(0, 1, 0))
        ellipsoid(strap, (s * 0.135, -0.012, 0.050), (0.008, 0.006, 0.008), rings=6, sections=8,
                  uv_fn=lambda d: swatch_uv("button"))
        PARTS.append(strap)


# ----------------------------------------------------------------------------
# DRESS: lathe with superellipse sections, skirt folds, lace collar, lace hem,
# puff sleeves with lace cuffs, thin belt with a bow at the back
# ----------------------------------------------------------------------------
PROFILE = [  # z, rx, ry, exponent
    (1.222, 0.047, 0.045, 2.0), (1.212, 0.070, 0.062, 2.0), (1.198, 0.105, 0.074, 2.2),
    (1.180, 0.132, 0.080, 2.6), (1.160, 0.145, 0.084, 2.8), (1.140, 0.150, 0.088, 2.8),
    (1.110, 0.152, 0.094, 2.5), (1.070, 0.150, 0.092, 2.3), (1.030, 0.136, 0.086, 2.1),
    (0.990, 0.125, 0.080, 2.0), (0.965, 0.124, 0.080, 2.0), (0.940, 0.135, 0.092, 2.0),
    (0.900, 0.160, 0.115, 2.0), (0.840, 0.192, 0.145, 2.0), (0.760, 0.222, 0.175, 2.0),
    (0.680, 0.246, 0.198, 2.0), (0.600, 0.262, 0.214, 2.0), (0.535, 0.270, 0.222, 2.0),
]
DRESS_SEG = 60
SEAM = math.pi / 2  # UV seam under the left arm (not visible from front/back camera)
FOLDS = 15


def dress_ring_params(n_rows=28):
    zs = [p[0] for p in PROFILE][::-1]
    cols = list(zip(*PROFILE))[1:]
    out = []
    # denser near the yoke
    ts = [(i / (n_rows - 1)) for i in range(n_rows)]
    z_top, z_bot = PROFILE[0][0], PROFILE[-1][0]
    for t in ts:
        tt = t ** 1.25 if t < 0.5 else t
        z = lerp(z_top, z_bot, tt)
        vals = [float(np.interp(z, zs, list(c)[::-1])) for c in cols]
        out.append((z, *vals))
    return out


def superellipse(theta, rx, ry, n):
    s, c = math.sin(theta), math.cos(theta)
    e = 2.0 / n
    return (rx * math.copysign(abs(s) ** e, s), -ry * math.copysign(abs(c) ** e, c))


def fold_amp(z):
    return 0.060 * smoothstep(0.95, 0.70, z)


def dress_point(theta, z, rx, ry, n, push=0.0):
    x, y = superellipse(theta, rx, ry, n)
    f = 1 + fold_amp(z) * math.sin(FOLDS * theta) + push
    return Vector((x * f, y * f, z))


def skirt_weights(p):
    upper = seg_blend(p, ["Spine", "Chest", "UpperChest", "Neck", "LeftShoulder", "RightShoulder"], sigma=0.03)
    hips = seg_blend(p, ["Hips", "Spine"], sigma=0.05)
    f = smoothstep(0.92, 0.56, p.z) * 0.55 * (1 - 0.6 * smoothstep(-0.02, 0.08, p.y))
    sl = 1 / (1 + math.exp(-p.x / 0.035))
    legs = {"LeftUpperLeg": f * sl, "RightUpperLeg": f * (1 - sl)}
    lower = {k: v * (1 - f) for k, v in hips.items()}
    for k, v in legs.items():
        if v > 0.005:
            lower[k] = lower.get(k, 0) + v
    w = mix_weights(lower, upper, smoothstep(0.93, 1.0, p.z))
    return w


def build_dress():
    dress = Part("Dress", skirt_weights, solidify=0.005)
    rings = dress_ring_params()
    thetas = [SEAM + TAU * j / DRESS_SEG for j in range(DRESS_SEG)]
    rows = [[dress_point(th, z, rx, ry, n) for th in thetas] for (z, rx, ry, n) in rings]
    # world-proportional UV unrolling (u = arc length around, v = arc length down)
    vlen = [0.0]
    for i in range(1, len(rows)):
        vlen.append(vlen[-1] + sum((rows[i][j] - rows[i - 1][j]).length for j in range(DRESS_SEG)) / DRESS_SEG)
    ulen = []
    for ring in rows:
        acc = [0.0]
        for j in range(DRESS_SEG):
            acc.append(acc[-1] + (ring[(j + 1) % DRESS_SEG] - ring[j]).length)
        ulen.append(acc)
    x0, y0, x1, y1 = R_DRESS
    cx = (x0 + x1) / 2

    def uvf(i, j, fi, fj):
        u = ulen[i][j] - ulen[i][-1] / 2
        return ((cx + u * PPM) / TEX, (y1 - 20 - vlen[i] * PPM) / TEX)

    grid_part(dress, rows, uvf, closed=True)
    PARTS.append(dress)
    assert max(abs(ulen[i][-1] / 2) for i in range(len(rows))) * PPM < (x1 - x0) / 2 - 8
    assert vlen[-1] * PPM < (y1 - y0) - 30

    # ---- lace hem trim (tile repeated per segment, scalloped edge)
    hem = Part("LaceHem", skirt_weights, solidify=0.003)
    z_h, rx_h, ry_h, n_h = rings[-1]
    n_seg, per = 22, 4
    cols = n_seg * per
    th = [SEAM + TAU * j / cols for j in range(cols)]
    hrows = []
    for i in range(3):
        t = i / 2
        ring = []
        for j in range(cols):
            phase = (j % per) / per
            scal = 0.011 * abs(math.sin(math.pi * 2 * phase)) * t
            z = z_h + 0.006 - (0.050 + scal) * t
            ring.append(dress_point(th[j], z, rx_h, ry_h, n_h, push=0.012 + 0.06 * t + 0.025 * t * math.sin(TAU * phase)))
        hrows.append(ring)

    def huv(i, j, fi, fj):
        local = (j - fj // per * per) / per  # 0..1 inside the segment
        return region_uv(R_LACE, local, 1 - i / 2)

    grid_part(hem, hrows, huv, closed=True)
    PARTS.append(hem)

    # ---- lace collar (Peter Pan, two rounded lobes, open at the front)
    collar = Part("LaceCollar", lambda p: seg_blend(p, ["UpperChest", "Neck", "LeftShoulder", "RightShoulder"], sigma=0.03),
                  solidify=0.003)
    # sample the dress surface along the profile by arc length near the yoke
    prof = dress_ring_params(200)

    def surface_at(theta, s):
        acc = 0.0
        prev = None
        for (z, rx, ry, n) in prof:
            p = dress_point(theta, z, rx, ry, n)
            if prev is not None:
                seg = (p - prev).length
                if acc + seg >= s:
                    return prev.lerp(p, (s - acc) / seg)
                acc += seg
            prev = p
        return prev

    n_seg_c, per_c = 14, 4
    colsc = n_seg_c * per_c + 1
    gap = 0.10
    th_c = [gap + (TAU - 2 * gap) * j / (colsc - 1) for j in range(colsc)]
    crow = []
    for i in range(4):
        t = i / 3
        ring = []
        for j, a in enumerate(th_c):
            ad = min(a, TAU - a)  # angular distance from front
            lobe = math.exp(-((ad - 0.55) / 0.55) ** 2)
            width = (0.034 + 0.062 * lobe) * (smoothstep(gap, 0.40, ad) ** 0.5 * 0.8 + 0.2)
            phase = ((j % per_c) / per_c) if j < colsc - 1 else 0.0
            width += 0.006 * abs(math.sin(math.pi * 2 * phase)) * t
            p = surface_at(a, 0.004 + width * t)
            nrm = Vector((p.x, p.y, 0.02)).normalized()
            ring.append(p + nrm * (0.005 + 0.007 * t) + Vector((0, 0, 0.004 * (1 - t))))
        crow.append(ring)

    def cuv(i, j, fi, fj):
        local = (j - fj // per_c * per_c) / per_c
        return region_uv(R_LACE, local, 1 - i / 3)

    grid_part(collar, crow, cuv, closed=False)
    PARTS.append(collar)

    # ---- belt + bow
    belt = Part("Belt", lambda p: seg_blend(p, ["Hips", "Spine"], sigma=0.05))
    zb = 0.962
    rx_b = float(np.interp(zb, [p[0] for p in PROFILE][::-1], [p[1] for p in PROFILE][::-1]))
    ry_b = float(np.interp(zb, [p[0] for p in PROFILE][::-1], [p[2] for p in PROFILE][::-1]))
    pts = [dress_point(SEAM + TAU * k / 24, zb, rx_b + 0.004, ry_b + 0.004, 2.0) for k in range(25)]
    tube(belt, pts, [0.009] * 25, sections=5, samples=48, uv_mode=("swatch", "belt"), flat=0.45, caps=False,
         normals=[Vector((p.x, p.y, 0)).normalized() for p in pts])
    knot = Vector((0, ry_b + 0.012, zb))
    ellipsoid(belt, knot, (0.014, 0.010, 0.012), rings=6, sections=10, uv_fn=lambda d: swatch_uv("belt"))
    for s in (1, -1):
        ellipsoid(belt, knot + Vector((s * 0.034, 0.004, 0.006)), (0.030, 0.009, 0.018),
                  axes=((s, 0, 0.25), (0, 1, 0), (-0.25 * s, 0, 1)), rings=8, sections=12,
                  uv_fn=lambda d: swatch_uv("belt"))
        tube(belt, [knot + Vector((s * 0.004, 0.006, -0.008)), knot + Vector((s * 0.018, 0.014, -0.06)),
                    knot + Vector((s * 0.030, 0.022, -0.11))], [0.008, 0.007, 0.005], sections=6, samples=8,
             uv_mode=("swatch", "belt"), flat=0.35, up_hint=(0, 1, 0))
    PARTS.append(belt)

    # ---- small pearl button + slit at the front of the bodice (sleeveless dress: no sleeves)
    btn = Part("Button", lambda p: {"UpperChest": 1.0})
    pz = 1.150
    front = dress_point(0.0, pz, *[float(np.interp(pz, [q[0] for q in PROFILE][::-1], [q[k] for q in PROFILE][::-1])) for k in (1, 2, 3)])
    ellipsoid(btn, front + Vector((0, -0.006, 0)), (0.0075, 0.005, 0.0075), rings=6, sections=10,
              uv_fn=lambda d: swatch_uv("button"))
    slit = [dress_point(0.0, z, *[float(np.interp(z, [q[0] for q in PROFILE][::-1], [q[k] for q in PROFILE][::-1])) for k in (1, 2, 3)]) + Vector((0, -0.002, 0)) for z in (1.140, 1.125, 1.110)]
    tube(btn, slit, [0.0016, 0.0016, 0.0008], sections=4, samples=6, uv_mode=("swatch", "belt"))
    PARTS.append(btn)


# ----------------------------------------------------------------------------
# TEXTURE ATLAS (numpy painting, written through bpy.data.images)
# ----------------------------------------------------------------------------
def srgb_to_linear(c):
    c = np.asarray(c, dtype=np.float32) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def paint_atlas(path):
    img = np.zeros((TEX, TEX, 3), dtype=np.float32)  # sRGB 0..1, row 0 = bottom (UV v=0)
    img[:] = np.array(COL["skin"]) / 255.0

    def col(name_or_rgb):
        c = COL[name_or_rgb] if isinstance(name_or_rgb, str) else name_or_rgb
        return np.array(c, dtype=np.float32) / 255.0

    def blend(R, mask, color):
        x0, y0, x1, y1 = R
        sub = img[y0:y1, x0:x1]
        m = mask[..., None]
        sub[:] = sub * (1 - m) + col(color) * m

    def coords(R):
        x0, y0, x1, y1 = R
        ys, xs = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        return xs + 0.5, ys + 0.5

    # swatches
    for name in SWATCH_ORDER:
        u, v = swatch_uv(name)
        x, y = int(u * TEX - SWATCH_SIZE / 2), int(v * TEX - SWATCH_SIZE / 2)
        img[y:y + SWATCH_SIZE, x:x + SWATCH_SIZE] = col(name)

    # fabric (dress + sleeves): taupe with soft weave noise and staggered white polka dots
    def fabric(R):
        x0, y0, x1, y1 = R
        X, Y = coords(R)
        noise = (np.random.rand(y1 - y0, x1 - x0).astype(np.float32) - 0.5) * 0.025
        base = col("dress")[None, None, :] * (1 + noise[..., None])
        img[y0:y1, x0:x1] = base
        sp = 0.062 * PPM  # dot spacing (metres -> px)
        r = 0.0115 * PPM
        gy = np.floor(Y / (sp * 0.866))
        ox = (gy % 2) * sp * 0.5
        cxp = (np.floor((X - ox) / sp) + 0.5) * sp + ox
        cyp = (gy + 0.5) * sp * 0.866
        d = np.sqrt((X - cxp) ** 2 + (Y - cyp) ** 2)
        mask = np.clip(r - d + 0.5, 0, 1)
        blend(R, mask, "dot")

    fabric(R_DRESS)
    fabric(R_SLEEVE)

    # lace tile: cream, eyelets, scalloped edge (bottom of tile = outer edge)
    x0, y0, x1, y1 = R_LACE
    X, Y = coords(R_LACE)
    u = (X - x0) / (x1 - x0)
    v = (Y - y0) / (y1 - y0)
    img[y0:y1, x0:x1] = col("white")
    shade = (175, 150, 140)
    scal = 0.10 + 0.10 * np.abs(np.sin(np.pi * 2 * u))
    edge = np.clip(1 - np.abs(v - scal) * 60, 0, 1) * 0.6
    blend(R_LACE, edge, (215, 200, 185))
    for k in range(4):  # eyelets
        cxk = (k + 0.5) / 4
        d = np.sqrt(((u - cxk) * 2.0) ** 2 + (v - 0.40) ** 2)
        blend(R_LACE, np.clip((0.085 - d) * 120, 0, 1), shade)
        for p in range(6):
            a = TAU * p / 6
            d2 = np.sqrt(((u - cxk - 0.06 * math.cos(a) / 2) * 2.0) ** 2 + (v - 0.40 - 0.13 * math.sin(a)) ** 2)
            blend(R_LACE, np.clip((0.028 - d2) * 160, 0, 1) * 0.8, shade)
    for k in range(8):  # small dots row
        d = np.sqrt(((u - (k + 0.5) / 8) * 2.0) ** 2 + (v - 0.70) ** 2)
        blend(R_LACE, np.clip((0.03 - d) * 160, 0, 1) * 0.7, shade)
    blend(R_LACE, np.clip(1 - np.abs(v - 0.86) * 90, 0, 1) * 0.5, (205, 190, 175))

    # face: skin + blush
    x0, y0, x1, y1 = R_FACE
    X, Y = coords(R_FACE)
    u = (X - x0 - 6) / (x1 - x0 - 12)
    v = (Y - y0 - 6) / (y1 - y0 - 12)
    img[y0:y1, x0:x1] = col("skin")
    for s in (1, -1):
        cu = (s * 0.090 + 0.17) / 0.34
        cv = (1.388 - 1.265) / 0.36
        d = ((u - cu) / 0.085) ** 2 + ((v - cv) / 0.055) ** 2
        blend(R_FACE, np.exp(-d * 2.2) * 0.55, (240, 140, 132))

    # hair: streaks along v
    x0, y0, x1, y1 = R_HAIR
    w = x1 - x0
    fine = np.convolve(np.random.randn(w + 40), np.ones(3) / 3, mode="same")[20:20 + w]
    coarse = np.convolve(np.random.randn(w + 200), np.hanning(41) / np.hanning(41).sum(), mode="same")[100:100 + w]
    val = np.clip(0.5 + 0.18 * fine + 0.9 * coarse, 0, 1)
    dark, light = col((46, 25, 19)), col((112, 64, 43))
    vgrad = np.linspace(0.85, 1.05, y1 - y0)[:, None, None]
    img[y0:y1, x0:x1] = (dark[None, None] * (1 - val[None, :, None]) + light[None, None] * val[None, :, None]) * vgrad

    # eye: sclera, iris gradient, pupil, highlights, lid shadow
    x0, y0, x1, y1 = R_EYE
    X, Y = coords(R_EYE)
    u = (X - x0 - 6) / (x1 - x0 - 12)
    v = (Y - y0 - 6) / (y1 - y0 - 12)
    img[y0:y1, x0:x1] = col((250, 248, 243))
    blend(R_EYE, smoothstep_np(0.70, 1.0, v) * 0.35, (150, 130, 125))
    di = np.sqrt(((u - 0.5) / 0.43) ** 2 + ((v - 0.48) / 0.47) ** 2)
    iris_col = np.stack([lerp_np(np.array(c0) / 255, np.array(c1) / 255, np.clip(v, 0, 1)) for c0, c1 in
                         [((150, 96, 58), (66, 38, 28))]], 0)[0]
    m = np.clip((1 - di) * 40, 0, 1)
    sub = img[y0:y1, x0:x1]
    sub[:] = sub * (1 - m[..., None]) + iris_col * m[..., None]
    blend(R_EYE, np.clip((di - 0.86) * 20, 0, 1) * m, (40, 24, 18))
    dp = np.sqrt(((u - 0.5) / 0.17) ** 2 + ((v - 0.48) / 0.19) ** 2)
    blend(R_EYE, np.clip((1 - dp) * 30, 0, 1), (22, 15, 12))
    for (hu, hv, hr) in ((0.62, 0.64, 0.075), (0.40, 0.34, 0.035)):
        dh = np.sqrt((u - hu) ** 2 + (v - hv) ** 2)
        blend(R_EYE, np.clip((hr - dh) * 120, 0, 1), (255, 255, 255))

    # shoe leather: gradient + stitch line
    x0, y0, x1, y1 = R_SHOE
    X, Y = coords(R_SHOE)
    u = (X - x0 - 6) / (x1 - x0 - 12)
    v = (Y - y0 - 6) / (y1 - y0 - 12)
    base = col("shoe")
    img[y0:y1, x0:x1] = base * (0.88 + 0.25 * np.clip(v, 0, 1))[..., None]
    # woven / perforated leather (diamond lattice) as on the reference sandals
    gu, gv = u * 46, v * 23
    du = np.abs((gu + gv) % 1 - 0.5)
    dv = np.abs((gu - gv) % 1 - 0.5)
    holes = np.clip((0.16 - np.sqrt((du - 0.5) ** 2 + (dv - 0.5) ** 2) * 0.5) * 40, 0, 1)
    weave = np.clip(1 - np.minimum(du, dv) * 9, 0, 1) * 0.35
    blend(R_SHOE, weave * (v > 0.22), (120, 92, 82))
    blend(R_SHOE, holes * (v > 0.22) * 0.7, (95, 70, 62))
    blend(R_SHOE, smoothstep_np(0.80, 0.86, v), COL["strap"])  # cream top edge
    stitch = (np.abs(v - 0.21) < 0.012) & ((np.floor(u * 40) % 2) == 0)
    blend(R_SHOE, stitch.astype(np.float32) * 0.8, (220, 205, 190))

    # write
    lin = srgb_to_linear(np.clip(img, 0, 1) * 255.0)
    rgba = np.concatenate([np.clip(img, 0, 1), np.ones((TEX, TEX, 1), np.float32)], axis=2)
    im = bpy.data.images.new("T_Heroine_BaseColor", TEX, TEX, alpha=False)
    im.pixels.foreach_set(rgba.ravel())
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    return im


def smoothstep_np(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return (t * t * (3 - 2 * t)).astype(np.float32)


def lerp_np(a, b, t):
    return a[None, None, :] * (1 - t[..., None]) + b[None, None, :] * t[..., None]


# ----------------------------------------------------------------------------
# Assembly
# ----------------------------------------------------------------------------
def part_to_mesh(part):
    me = bpy.data.meshes.new(part.name)
    me.from_pydata([tuple(v) for v in part.verts], [], part.faces)
    uvl = me.uv_layers.new(name="UVMap")
    li = 0
    for fi, poly in enumerate(me.polygons):
        for k, loop in enumerate(poly.loop_indices):
            uvl.data[loop].uv = part.uvs[fi][k]
    me.validate(clean_customdata=False)
    if part.smooth:
        for p in me.polygons:
            p.use_smooth = True
    if part.solidify > 0:
        obj = bpy.data.objects.new(part.name + "_tmp", me)
        bpy.context.scene.collection.objects.link(obj)
        mod = obj.modifiers.new("Solidify", "SOLIDIFY")
        mod.thickness = part.solidify
        mod.offset = -1.0
        mod.use_rim = True
        mod.use_even_offset = True
        dg = bpy.context.evaluated_depsgraph_get()
        me2 = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
        bpy.data.objects.remove(obj)
        bpy.data.meshes.remove(me)
        me2.name = part.name
        me = me2
    return me


def assemble(material):
    bm = bmesh.new()
    weights = []
    for part in PARTS:
        me = part_to_mesh(part)
        for v in me.vertices:
            weights.append(part.weight_fn(Vector(v.co)))
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new("Heroine_Mesh")
    bm.to_mesh(me)
    for v in me.vertices:
        v.co = body_remap(v.co)
    bm.free()
    assert len(me.vertices) == len(weights), (len(me.vertices), len(weights))
    me.materials.append(material)
    obj = bpy.data.objects.new("Heroine_Mesh", me)
    bpy.context.scene.collection.objects.link(obj)
    groups = {}
    for i, w in enumerate(weights):
        for name, val in w.items():
            if name not in groups:
                groups[name] = obj.vertex_groups.new(name=name)
            groups[name].add([i], float(val), "REPLACE")
    return obj


def make_material(image):
    mat = bpy.data.materials.new("M_Heroine")
    try:
        mat.use_nodes = True
    except Exception:
        pass
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.interpolation = "Linear"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.72
    for key in ("Specular IOR Level", "Specular"):
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = 0.3
            break
    return mat


def make_armature():
    arm_data = bpy.data.armatures.new("HeroineRig")
    arm = bpy.data.objects.new("HeroineRig", arm_data)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    ebs = {}
    order = list(BONES.keys())
    for name in order:
        h, t, p = BONES[name]
        eb = arm_data.edit_bones.new(name)
        eb.head, eb.tail = body_remap(h), body_remap(t)
        eb.roll = 0.0
        ebs[name] = eb
    for name in order:
        p = BONES[name][2]
        if p:
            ebs[name].parent = ebs[p]
            ebs[name].use_connect = (Vector(BONES[p][1]) - Vector(BONES[name][0])).length < 1e-4
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return arm


# ----------------------------------------------------------------------------
# Animation helpers: rotations given in armature rest axes (intuitive), converted to bone-local
# ----------------------------------------------------------------------------
AX = {"X": Vector((1, 0, 0)), "Y": Vector((0, 1, 0)), "Z": Vector((0, 0, 1))}
MIRROR_SIGN = {"X": 1, "Y": -1, "Z": -1}


def q_from(spec):
    q = Quaternion()
    for axis, deg in spec:
        q = Quaternion(AX[axis], math.radians(deg)) @ q
    return q


def apply_pose(arm, pose, hips_offset=(0, 0, 0)):
    for pb in arm.pose.bones:
        pb.rotation_quaternion = Quaternion()
        pb.location = Vector()
    for name, spec in pose.items():
        pb = arm.pose.bones.get(name)
        if pb is None:  # e.g. legacy ponytail keys: the curly bun is rigid on the head
            continue
        R = pb.bone.matrix_local.to_3x3()
        Q = q_from(spec).to_matrix()
        pb.rotation_quaternion = (R.inverted() @ Q @ R).to_quaternion()
    hb = arm.pose.bones["Hips"]
    R = hb.bone.matrix_local.to_3x3()
    hb.location = R.inverted() @ Vector(hips_offset)


def mirror(spec):
    return [(a, d * MIRROR_SIGN[a]) for a, d in spec]


def sided(pose_left, pose_right=None):
    """pose_left: {'UpperArm': spec,...} for the left side; right = mirrored unless given."""
    out = {}
    for k, v in pose_left.items():
        out["Left" + k] = v
    if pose_right is None:
        for k, v in pose_left.items():
            out["Right" + k] = mirror(v)
    else:
        for k, v in pose_right.items():
            out["Right" + k] = mirror(v)
    return out


def leg(thigh_fwd, knee, foot, spread=0.0):
    return {"UpperLeg": [("Y", -spread), ("X", -thigh_fwd)], "LowerLeg": [("X", knee)], "Foot": [("X", foot)]}


def arm_p(lower, swing_fwd, elbow, twist=0.0):
    # lower: degrees down from T-pose; swing_fwd: forward swing; elbow: bend forward
    return {"Shoulder": [], "UpperArm": [("Y", lower), ("X", -swing_fwd)], "LowerArm": [("Z", -elbow)],
            "Hand": [("X", twist)]}


def merge(*dicts):
    out = {}
    for d in dicts:
        for k, v in d.items():
            out[k] = out.get(k, []) + list(v)
    return out


def side_pose(left_leg, right_leg, left_arm, right_arm):
    out = {}
    for k, v in left_leg.items():
        out["Left" + k] = v
    for k, v in right_leg.items():
        out["Right" + k] = mirror(v)
    for k, v in left_arm.items():
        out["Left" + k] = v
    for k, v in right_arm.items():
        out["Right" + k] = mirror(v)
    return out


def run_pose(p, lean=0.0):
    """Run cycle pose at phase p (radians). lean>0 leans towards the character's left."""
    def leg_at(ph):
        swing = 10 + 38 * math.sin(ph)
        knee = 14 + 80 * max(0.0, math.cos(ph + 0.25)) ** 1.4
        foot = 8 - 24 * math.sin(ph)
        return leg(swing, knee, foot)

    def arm_at(ph):
        return arm_p(62, 34 * math.sin(ph + math.pi) + 6, 88 + 8 * math.sin(ph))

    body = {
        "Spine": [("X", 9), ("Z", 7 * math.sin(p)), ("Y", lean * 0.6)],
        "Chest": [("X", 4), ("Z", 6 * math.sin(p)), ("Y", lean * 0.4)],
        "UpperChest": [("X", 1)],
        "Neck": [("X", -5)],
        "Head": [("X", -6 + 2 * math.sin(2 * p)), ("Z", -4 * math.sin(p)), ("Y", -lean * 0.5)],
        "Hips": [("Z", -9 * math.sin(p)), ("Y", lean * 0.3)],
        "Ponytail1": [("X", 18 + 12 * math.sin(2 * p - 1.2)), ("Y", 10 * math.sin(p - 0.8))],
        "Ponytail2": [("X", 10 + 10 * math.sin(2 * p - 2.0)), ("Y", 8 * math.sin(p - 1.6))],
    }
    pose = merge(body, side_pose(leg_at(p), leg_at(p + math.pi), arm_at(p), arm_at(p + math.pi)))
    bob = -0.03 * math.cos(2 * (p - math.pi / 2 - 0.3)) + 0.012
    return pose, (0, 0, bob)


def idle_pose(p):
    breath = math.sin(p)
    body = {
        "Spine": [("X", 1.0 * breath)],
        "Chest": [("X", 1.5 * breath)],
        "Neck": [("X", -1.0 * breath)],
        "Head": [("Z", 4 * math.sin(p)), ("Y", 2.5 * math.sin(p + 0.7)), ("X", 1.5)],
        "Hips": [("Y", 1.5 * math.sin(p))],
        "Ponytail1": [("X", 4 + 3 * math.sin(p - 0.6)), ("Y", 5 * math.sin(p - 0.9))],
        "Ponytail2": [("X", 2 + 2 * math.sin(p - 1.2)), ("Y", 4 * math.sin(p - 1.4))],
    }
    la = arm_p(66 + 1.5 * breath, 4, 14, 0)
    ra = arm_p(66 + 1.5 * breath, 4, 14, 0)
    ll = leg(1, 2, -1, spread=2.5)
    rl = leg(1, 2, -1, spread=2.5)
    return merge(body, side_pose(ll, rl, la, ra)), (0, 0, -0.004 + 0.004 * breath)


# ----------------------------------------------------------------------------
# Actions
# ----------------------------------------------------------------------------
FPS = 30


def bake_action(arm, name, frames, loop):
    """frames: list of (frame, pose, hips_offset)."""
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    if arm.animation_data is None:
        arm.animation_data_create()
    arm.animation_data.action = act
    for f, pose, off in frames:
        apply_pose(arm, pose, off)
        for pb in arm.pose.bones:
            pb.keyframe_insert("rotation_quaternion", frame=f, group=pb.name)
        arm.pose.bones["Hips"].keyframe_insert("location", frame=f, group="Hips")
    # Make loops seamless with linear-free bezier; non loops keep auto clamped handles
    try:
        fcurves = act.fcurves
    except AttributeError:
        fcurves = [fc for layer in act.layers for strip in layer.strips for cb in strip.channelbags for fc in cb.fcurves]
    for fc in fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
    try:
        act.frame_range = (frames[0][0], frames[-1][0])
        act.use_frame_range = True
        act.use_cyclic = bool(loop)
    except Exception:
        pass
    return act


def build_actions(arm):
    acts = []
    # Idle: 2.4 s loop
    n = 72
    acts.append(bake_action(arm, "Idle", [(f, *idle_pose(TAU * f / n)) for f in range(0, n + 1, 6)], True))
    # Run: 0.667 s cycle (2 steps), in place
    n = 20
    acts.append(bake_action(arm, "Run", [(f, *run_pose(TAU * f / n)) for f in range(0, n + 1, 2)], True))

    # Jump: anticipation -> take-off -> tuck -> land, in place (height is driven by gameplay code)
    base_body = {"Neck": [("X", -4)], "Head": [("X", -6)]}
    keys = [
        (0, merge(base_body, {"Spine": [("X", 16)], "Chest": [("X", 6)]},
                  side_pose(leg(38, 72, -8), leg(30, 64, -6), arm_p(70, -40, 30), arm_p(70, -40, 30))), (0, 0, -0.075)),
        (5, merge(base_body, {"Spine": [("X", -4)], "Chest": [("X", -3)], "Ponytail1": [("X", 30)]},
                  side_pose(leg(-6, 6, 34), leg(4, 14, 30), arm_p(78, 140, 20), arm_p(78, 130, 20))), (0, 0, 0.02)),
        (11, merge(base_body, {"Spine": [("X", 14)], "Chest": [("X", 6)], "Ponytail1": [("X", -10)],
                               "Ponytail2": [("X", -10)]},
                   side_pose(leg(78, 112, 22), leg(58, 96, 18), arm_p(35, 15, 50), arm_p(35, 15, 50))), (0, 0, 0.0)),
        (18, merge(base_body, {"Spine": [("X", 8)], "Ponytail1": [("X", -18)]},
                   side_pose(leg(36, 40, 10), leg(24, 30, 12), arm_p(20, 10, 30), arm_p(20, 10, 30))), (0, 0, 0.0)),
        (22, merge(base_body, {"Spine": [("X", 20)], "Chest": [("X", 6)], "Ponytail1": [("X", 26)]},
                   side_pose(leg(46, 84, -10), leg(40, 78, -10), arm_p(55, 25, 40), arm_p(55, 25, 40))), (0, 0, -0.07)),
    ]
    rp, ro = run_pose(0.0)
    keys.append((27, rp, ro))
    acts.append(bake_action(arm, "Jump", keys, False))

    # Slide: drop low, lean back, lead leg extended, hold, recover
    slide = merge({"Spine": [("X", -32)], "Chest": [("X", -8)], "Neck": [("X", 14)], "Head": [("X", 16)],
                   "Hips": [("Z", 8)], "Ponytail1": [("X", 45)], "Ponytail2": [("X", 15)]},
                  side_pose(leg(82, 8, -12, spread=4), leg(30, 118, 20, spread=-6),
                            arm_p(62, -42, 18), arm_p(35, 48, 34)))
    slide2 = merge({"Spine": [("X", -30)], "Chest": [("X", -9)], "Neck": [("X", 13)], "Head": [("X", 15)],
                    "Hips": [("Z", 8)], "Ponytail1": [("X", 50)], "Ponytail2": [("X", 20)]},
                   side_pose(leg(80, 10, -10, spread=4), leg(30, 116, 22, spread=-6),
                             arm_p(64, -40, 20), arm_p(33, 50, 36)))
    keys = [(0, *run_pose(0.0))]
    keys.append((4, merge({"Spine": [("X", 4)], "Neck": [("X", 4)]},
                          side_pose(leg(50, 50, 0), leg(10, 90, 20), arm_p(60, -20, 40), arm_p(50, 30, 40))), (0, 0, -0.17)))
    keys.append((8, slide, (0, -0.05, -0.345)))
    keys.append((16, slide2, (0, -0.05, -0.34)))
    keys.append((24, slide, (0, -0.05, -0.345)))
    keys.append((28, merge({"Spine": [("X", 12)]},
                           side_pose(leg(40, 70, 0), leg(20, 100, 10), arm_p(65, -20, 60), arm_p(65, 20, 60))), (0, 0, -0.14)))
    keys.append((32, *run_pose(0.0)))
    acts.append(bake_action(arm, "Slide", keys, False))

    # Lane changes: lean + side step from the run pose (12 frames = 0.4 s)
    for name, sgn in (("Left", 1), ("Right", -1)):
        keys = []
        for f in (0, 3, 6, 9, 12):
            amount = math.sin(math.pi * f / 12)
            p = TAU * f / 20
            pose, off = run_pose(p, lean=24 * sgn * amount)
            lead, trail = ("Left", "Right") if sgn > 0 else ("Right", "Left")
            extra = {lead + "UpperLeg": [("Y", -14 * amount * (1 if sgn > 0 else -1))],
                     trail + "UpperArm": [("Y", 28 * amount * sgn)],
                     lead + "UpperArm": [("Y", 6 * amount * (1 if sgn > 0 else -1))]}
            pose = merge(pose, extra)
            keys.append((f, pose, (0.04 * sgn * amount, off[1], off[2])))
        acts.append(bake_action(arm, name, keys, False))
    return acts


# ----------------------------------------------------------------------------
# Rendering (Cycles CPU, previews only)
# ----------------------------------------------------------------------------
def setup_render():
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = ARGS.samples
    try:
        sc.cycles.use_denoising = True
    except Exception:
        pass
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("World")
    sc.world = world
    try:
        world.use_nodes = True
    except Exception:
        pass
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.32, 0.42, 0.50, 1)
    bg.inputs["Strength"].default_value = 0.9
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.2
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(-35))
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "SUN"))
    fill.data.energy = 1.0
    fill.rotation_euler = (math.radians(60), 0, math.radians(150))
    sc.collection.objects.link(fill)
    ground = bpy.data.meshes.new("Ground")
    ground.from_pydata([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [], [(0, 1, 2, 3)])
    gobj = bpy.data.objects.new("Ground", ground)
    gm = bpy.data.materials.new("GroundMat")
    try:
        gm.use_nodes = True
    except Exception:
        pass
    gb = next(n for n in gm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    gb.inputs["Base Color"].default_value = (0.20, 0.25, 0.28, 1)
    ground.materials.append(gm)
    sc.collection.objects.link(gobj)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    cam.data.lens = 70
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam, gobj, [sun, fill]


def look_at(cam, eye, target):
    cam.location = Vector(eye)
    d = Vector(target) - Vector(eye)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def render(path, res=(900, 1200)):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def montage(paths, cols, out):
    ims = []
    for p in paths:
        im = bpy.data.images.load(p)
        w, h = im.size
        a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)
        ims.append(a)
        bpy.data.images.remove(im)
    h, w = ims[0].shape[:2]
    rows = math.ceil(len(ims) / cols)
    canvas = np.ones((rows * h, cols * w, 4), np.float32)
    for k, a in enumerate(ims):
        r, c = k // cols, k % cols
        canvas[(rows - 1 - r) * h:(rows - r) * h, c * w:(c + 1) * w] = a
    im = bpy.data.images.new("montage", cols * w, rows * h, alpha=False)
    im.pixels.foreach_set(canvas.ravel())
    im.filepath_raw = out
    im.file_format = "JPEG"
    bpy.context.scene.render.image_settings.quality = 88
    im.save()
    bpy.data.images.remove(im)
    for p in paths:
        os.remove(p)


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0

    tex_path = os.path.join(OUT_UNITY, "Textures", "T_Heroine_BaseColor.png")
    image = paint_atlas(tex_path)
    image.filepath = tex_path
    mat = make_material(image)

    build_head()
    build_hair()
    build_body()
    build_shoes()
    build_dress()
    mesh_obj = assemble(mat)

    arm = make_armature()
    mesh_obj.parent = arm
    mod = mesh_obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm

    tris = sum(len(p.vertices) - 2 for p in mesh_obj.data.polygons)
    print(f"[heroine] vertices={len(mesh_obj.data.vertices)} triangles={tris} bones={len(arm.data.bones)}")

    acts = build_actions(arm)
    print("[heroine] actions:", [a.name for a in acts])

    # leave Idle active, rest pose for export
    arm.animation_data.action = bpy.data.actions["Idle"]
    sc.frame_set(0)

    # ---------------- exports
    glb = os.path.join(OUT_ART, "Heroine.glb")
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", export_animation_mode="ACTIONS",
                              export_skins=True, export_yup=True, export_apply=False,
                              export_force_sampling=True, export_optimize_animation_size=False,
                              export_def_bones=True, export_image_format="AUTO")
    fbx = os.path.join(OUT_UNITY, "Models", "Heroine.fbx")
    bpy.ops.export_scene.fbx(filepath=fbx, use_selection=False, object_types={"ARMATURE", "MESH"},
                             apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
                             add_leaf_bones=False, use_armature_deform_only=True, mesh_smooth_type="FACE",
                             bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
                             bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
                             path_mode="STRIP", embed_textures=False, primary_bone_axis="Y", secondary_bone_axis="X")

    # ---------------- previews
    if not ARGS.no_render:
        cam, ground, lights = setup_render()
        arm.animation_data.action = None
        for pb in arm.pose.bones:
            pb.rotation_quaternion = Quaternion()
            pb.location = Vector()
        tmp = os.path.join(OUT_DOC, "_tmp")
        os.makedirs(tmp, exist_ok=True)
        # turntable of the idle pose
        arm.animation_data.action = bpy.data.actions["Idle"]
        shots = []
        for k, (eye, tgt) in enumerate([((0.0, -4.0, 0.95), (0, 0, 0.76)), ((2.3, -3.2, 1.10), (0, 0, 0.76)),
                                        ((0.0, 4.0, 1.0), (0, 0, 0.76)), ((-4.0, 0.0, 0.95), (0, 0, 0.76))]):
            sc.frame_set(0)
            look_at(cam, eye, tgt)
            p = os.path.join(tmp, f"turn_{k}.png")
            render(p, (600, 900))
            shots.append(p)
        montage(shots, 4, os.path.join(OUT_DOC, "heroine_turnaround.jpg"))
        # face close-up
        sc.frame_set(0)
        look_at(cam, (0.30, -1.35, 1.27), (0, 0, 1.22))
        render(os.path.join(OUT_DOC, "heroine_face.png"), (800, 800))
        # T-pose (rig rest pose)
        arm.animation_data.action = None
        for pb in arm.pose.bones:
            pb.rotation_quaternion = Quaternion()
            pb.location = Vector()
        arm.data.pose_position = "REST"
        look_at(cam, (1.6, -4.4, 1.0), (0, 0, 0.85))
        render(os.path.join(OUT_DOC, "heroine_tpose.png"), (1000, 900))
        arm.data.pose_position = "POSE"
        # home-screen pose (Run, transparent background) used by Tools/ui/build_home_ui.py mock-up
        arm.animation_data.action = bpy.data.actions["Run"]
        sc.frame_set(5)
        ground.hide_render = True
        sc.render.film_transparent = True
        look_at(cam, (0.9, -3.7, 1.05), (0, 0, 0.72))
        render(os.path.join(OUT_DOC, "heroine_menu_pose.png"), (640, 1000))
        sc.render.film_transparent = False
        ground.hide_render = False
        # animation sheets
        shots = []
        for name, frames in (("Idle", [0, 18, 36, 54]), ("Run", [0, 5, 10, 15]), ("Jump", [0, 5, 11, 22]),
                             ("Slide", [0, 4, 8, 28]), ("Left", [0, 3, 6, 12]), ("Right", [0, 3, 6, 12])):
            arm.animation_data.action = bpy.data.actions[name]
            for f in frames:
                sc.frame_set(f)
                look_at(cam, (3.4, -3.4, 1.15), (0, 0, 0.75))
                p = os.path.join(tmp, f"{name}_{f}.png")
                render(p, (360, 480))
                shots.append(p)
        montage(shots, 4, os.path.join(OUT_DOC, "heroine_animations.jpg"))
        os.rmdir(tmp)
        for o in [cam, ground] + lights:
            bpy.data.objects.remove(o)
        arm.animation_data.action = bpy.data.actions["Idle"]
        sc.frame_set(0)

    image.filepath = "//../../../Assets/Characters/Heroine/Textures/T_Heroine_BaseColor.png"
    blend = os.path.join(OUT_ART, "Heroine.blend")
    if os.path.exists(blend):
        os.remove(blend)  # avoid Heroine.blend1 backups
    bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True, relative_remap=False)
    print("[heroine] done")


if __name__ == "__main__":
    main()
