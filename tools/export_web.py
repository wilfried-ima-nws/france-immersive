"""Exporte le monde 3D (même code que la scène Blender) en données binaires pour le site web.
Repère three.js : X = x (est), Y = z (haut), Z = -y (sud)."""
import sys, json, math, struct, random, time
from unittest.mock import MagicMock
for m in ("bpy", "bmesh", "mathutils"):
    sys.modules[m] = MagicMock()
import importlib.util
spec = importlib.util.spec_from_file_location("fp", "/home/claude/france_previz.py")
fp = importlib.util.module_from_spec(spec); spec.loader.exec_module(fp)
import numpy as np
from skimage import measure

OUT = "/home/claude/site/data/"
import os; os.makedirs(OUT, exist_ok=True)
T0 = time.time()

def T(x, y, z):  # Blender → three
    return (x, z, -y)

blob = bytearray()
def put(arr, dtype):
    global blob
    a = np.asarray(arr, dtype=dtype)
    while len(blob) % 4: blob.append(0)
    off = len(blob)
    blob += a.tobytes()
    return {"off": off, "len": int(a.size), "type": dtype}

# ------------------------------------------------------------------ terrain
def srgb(h):
    h = h.lstrip("#"); return [int(h[i:i+2], 16) for i in (0, 2, 4)]
def mix(a, b, t):
    t = max(0.0, min(1.0, t)); return [a[i] + (b[i] - a[i]) * t for i in range(3)]

FIELD = [srgb(c) for c in ("#4d6d2c", "#61792f", "#6f8a3c", "#b5a05e", "#c7b277", "#7b6047", "#567b3a", "#8a8a45")]
C = {k: srgb(v) for k, v in dict(
    foret="#2f4a22", craie="#dcd8cc", craie2="#aaa597", sable="#6b6253", galets="#a9a59c", ocre1="#a9462a",
    ocre2="#cf7536", ocre3="#e2aa5c", calc1="#a49d8e", calc2="#7f796d", calc3="#c2bba9", roche1="#57534e",
    roche2="#78736b", neige="#eef2f8", paves="#6c6862", quai="#a59d8b", pelouse="#527d36", gravier="#d2c7ac",
    garr1="#8c7c57", garr2="#6c7046", alp1="#4f6a2d", alp2="#6f7a3e").items()}

def tcolor(x, y, z, nz):
    m = fp.TMAT_NAMES[fp.terrain_mat(x, y, z, nz)]
    n = fp.vnoise(x / 40.0, y / 40.0, 77) * 0.5 + 0.5
    if m == "T_Champs":
        wx, wy = x + 25 * fp.vnoise(x / 120, y / 120, 3), y + 25 * fp.vnoise(x / 120, y / 120, 4)
        cell = fp._hash(int(math.floor(wx / 85.0)), int(math.floor(wy / 65.0)), 91)
        c = FIELD[int(cell * len(FIELD)) % len(FIELD)]
        return mix(c, [v * 0.8 for v in c], n * 0.6)
    if m == "T_Foret_sol": return mix(C["foret"], [60, 85, 40], n)
    if m == "T_Craie_falaise":
        band = 0.5 + 0.5 * math.sin(z * 0.9 + 2 * fp.vnoise(x / 15, z / 15, 5))
        return mix(C["craie"], C["craie2"], band * 0.6)
    if m == "T_Sable_humide": return mix(C["sable"], [92, 84, 70], n)
    if m == "T_Galets": return mix(C["galets"], [190, 186, 178], n)
    if m == "T_Ocre":
        band = 0.5 + 0.5 * math.sin(z * 0.45 + 3 * fp.vnoise(x / 30, y / 30, 6))
        return mix(mix(C["ocre1"], C["ocre2"], band), C["ocre3"], n * 0.5)
    if m == "T_Calcaire": return mix(mix(C["calc2"], C["calc1"], n), C["calc3"], 0.3 * (0.5 + 0.5 * math.sin(z * 0.6)))
    if m == "T_Roche_alpine": return mix(C["roche1"], C["roche2"], n)
    if m == "T_Neige_glacier": return C["neige"]
    if m == "T_Paves_Paris": return mix(C["paves"], [120, 115, 108], n * 0.5)
    if m == "T_Gravier_jardin": return C["gravier"]
    if m == "T_Garrigue": return mix(C["garr1"], C["garr2"], n)
    if m == "T_Pelouse": return mix(C["pelouse"], [70, 110, 48], n * 0.5)
    if m == "T_Quai_pierre": return C["quai"]
    if m == "T_Alpage":
        zz = z + 70 * fp.vnoise(x / 80, y / 80, 8)
        snow = fp.smooth(205, 255, zz) * fp.smooth(0.30, 0.55, nz)
        grass = fp.smooth(205, 150, zz) * fp.smooth(0.70, 0.86, nz)
        rock = mix(C["roche1"], C["roche2"], n)
        c = mix(rock, mix(C["alp1"], C["alp2"], n), grass)
        return mix(c, C["neige"], snow)
    return [128, 128, 128]

ZONES = [  # niveau, x0, x1, y0, y1, pas
    (0, -2200, 4600, -2000, 2800, 50.0),
    (1, -800, 3300, -700, 1100, 10.0),
    (2, -450, 500, -300, 300, 5.0), (2, 500, 860, -200, 260, 5.0), (2, 860, 1400, 100, 620, 5.0),
    (2, 1400, 2150, 100, 450, 5.0), (2, 2150, 3150, -250, 650, 5.0),
    (3, 880, 1200, 120, 280, 2.5), (3, 1200, 1340, 360, 500, 2.5), (3, 1760, 2140, 160, 280, 2.5),
]
terrain = []
for lvl, x0, x1, y0, y1, st in ZONES:
    nx, ny = int(round((x1 - x0) / st)) + 1, int(round((y1 - y0) / st)) + 1
    H = np.zeros((ny, nx), np.float32)
    for j in range(ny):
        for i in range(nx):
            H[j, i] = fp.height(x0 + i * st, y0 + j * st)
    gy, gx = np.gradient(H, st)
    NZ = 1.0 / np.sqrt(1 + gx * gx + gy * gy)
    col = np.zeros((ny, nx, 3), np.uint8)
    for j in range(ny):
        for i in range(nx):
            col[j, i] = [max(0, min(255, int(v))) for v in tcolor(x0 + i * st, y0 + j * st, float(H[j, i]), float(NZ[j, i]))]
    terrain.append({"level": lvl, "x0": x0, "y0": y0, "step": st, "nx": nx, "ny": ny,
                    "h": put(H.ravel(), "<f4"), "c": put(col.ravel(), "u1")})
    print("terrain", lvl, x0, nx, ny, round(time.time() - T0, 1))

# ------------------------------------------------------------- monuments
captured = []
class Cap:
    def __init__(self, name): self.name = name; self.modifiers = MagicMock(); self.data = MagicMock()
def fake_build(self, name, mats, c, smooth=False):
    captured.append(dict(name=name, v=list(self.v), f=list(self.f), m=list(self.m), uv=list(self.uv),
                         mats=list(mats), smooth=smooth))
    return Cap(name)
fp.MB.build = fake_build

class KD(dict):
    def __missing__(self, k): return k
fp.MAT = KD()
fp.SCENE = MagicMock()
fp.path_samples()
for fn in (fp.build_paris_buildings, fp.build_bridges, fp.build_eiffel, fp.build_chambord, fp.build_msm,
           fp.build_lavender, fp.build_gordes, fp.build_seine_water, fp.build_verdon_water, fp.build_annecy):
    fn()
errs = [r for r in fp.REPORT if r.startswith("ERREUR")]
print("\n".join(errs) or "builders OK", [c["name"] for c in captured])

REGION = {"Paris": "paris", "Chambord": "loire", "Mont": "normandie", "Etretat": "normandie", "Provence": "provence",
          "Seine": "paris", "Riviere": "provence", "Lac": "alpes"}
DEST = {"Paris_Tour_Eiffel_treillis": "tour-eiffel", "Paris_Tour_Eiffel_plateformes": "tour-eiffel",
        "Chambord_Chateau": "chambord", "Chambord_Jardins_a_la_francaise": "chambord",
        "Mont_Saint_Michel_Abbaye_et_village": "mont-saint-michel", "Provence_Gordes": "gordes",
        "Etretat_Porte_d_Aval": "etretat", "Etretat_Manneporte": "etretat", "Etretat_Aiguille": "etretat",
        "Riviere_Verdon": "verdon", "Lac_d_Annecy": "annecy", "Provence_Lavande_Luberon": "gordes"}

meshes = []
def emit_mesh(name, verts, faces, mats, matnames, uvs=None, smooth=False):
    """verts Blender coords; faces = polygones ; regroupés par matériau ; sommets dupliqués par face (ombrage plat)
    sauf smooth=True (indices partagés)."""
    order = sorted(range(len(faces)), key=lambda i: mats[i])
    P, I, UV, groups = [], [], [], []
    cur, start = None, 0
    for fi in order:
        f = faces[fi]; mi = mats[fi]
        if mi != cur:
            if cur is not None: groups.append({"mat": matnames[cur], "start": start, "count": len(I) - start})
            cur, start = mi, len(I)
        if smooth:
            ids = list(f)
        else:
            ids = []
            for k, vi in enumerate(f):
                ids.append(len(P) // 3)
                P.extend(T(*verts[vi]))
                if uvs is not None: UV.extend(uvs[fi][k])
        for k in range(1, len(ids) - 1):
            I.extend((ids[0], ids[k], ids[k + 1]))
    if cur is not None: groups.append({"mat": matnames[cur], "start": start, "count": len(I) - start})
    if smooth:
        for v in verts: P.extend(T(*v))
    nverts = len(P) // 3
    rec = {"name": name, "region": next((r for k, r in REGION.items() if name.startswith(k)), "france"),
           "dest": DEST.get(name), "smooth": smooth, "groups": groups,
           "pos": put(P, "<f4"), "idx": put(I, "<u4" if nverts > 65535 else "<u2")}
    if UV: rec["uv"] = put(UV, "<f4")
    meshes.append(rec)
    print("mesh", name, nverts, "verts", len(I) // 3, "tris")

for c in captured:
    if c["name"] == "Paris_Tour_Eiffel_treillis":
        # treillis : chaque arête → poutre carrée
        edges = set()
        for f in c["f"]:
            for k in range(len(f)):
                a, b = f[k], f[(k + 1) % len(f)]
                edges.add((min(a, b), max(a, b)))
        V, F = [], []
        for a, b in edges:
            pa, pb = np.array(c["v"][a]), np.array(c["v"][b])
            d = pb - pa; L = np.linalg.norm(d)
            if L < 1e-6: continue
            d /= L
            up = np.array([0, 0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0, 0])
            u = np.cross(d, up); u /= np.linalg.norm(u); w = np.cross(d, u)
            r = 0.13
            ring = [u * r + w * r, -u * r + w * r, -u * r - w * r, u * r - w * r]
            base = len(V)
            for q in ring: V.append(tuple(pa + q))
            for q in ring: V.append(tuple(pb + q))
            for k in range(4):
                F.append((base + k, base + (k + 1) % 4, base + 4 + (k + 1) % 4, base + 4 + k))
        emit_mesh(c["name"], V, F, [0] * len(F), c["mats"])
        continue
    if c["name"] in ("Seine", "Riviere_Verdon", "Lac_d_Annecy"):
        emit_mesh(c["name"], c["v"], c["f"], c["m"], c["mats"], smooth=True)
        continue
    smooth = c["name"] == "Provence_Lavande_Luberon"
    uvs = c["uv"] if c["name"] == "Paris_Immeubles_Haussmanniens" else None
    emit_mesh(c["name"], c["v"], c["f"], c["m"], c["mats"], uvs=uvs, smooth=smooth)

# ---------------------------------------------------- arches d'Étretat (SDF + marching cubes)
def arch_mesh(name, xc, w, depth, h, hole_r, hole_z, seed):
    yc = fp.cliff_coast_y(xc)
    res = 0.7
    xs = np.arange(xc - w / 2 - 3, xc + w / 2 + 3, res)
    ys = np.arange(yc - 10, yc + depth + 4, res)
    zs = np.arange(-4, h + 3, res)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    # boîte arrondie
    qx = np.abs(X - xc) - w / 2; qy = np.abs(Y - (yc + depth / 2 - 5)) - (depth + 10) / 2; qz = np.abs(Z - (h - 4) / 2) - (h + 4) / 2
    box = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2 + np.maximum(qz, 0) ** 2) + np.minimum(np.maximum(qx, np.maximum(qy, qz)), 0) - 1.5
    # trou elliptique (axe parallèle à la côte)
    hy, hz = yc + depth * 0.55, hole_z
    hole = np.sqrt(((Y - hy) / (hole_r * 0.6)) ** 2 + ((Z - hz) / (hole_r * 1.25)) ** 2) - 1.0
    hole = hole * hole_r * 0.8
    sdf = np.maximum(box, -hole)
    # érosion
    rng = np.random.RandomState(seed)
    noise = np.zeros_like(sdf)
    for octv, amp in ((6.0, 1.4), (3.0, 0.7), (1.5, 0.35)):
        ph = rng.rand(3) * 10
        noise += amp * (np.sin(X / octv + ph[0]) * np.sin(Y / octv * 1.3 + ph[1]) * np.sin(Z / octv * 0.9 + ph[2]))
    sdf = sdf + noise
    verts, faces, normals, _ = measure.marching_cubes(sdf, 0.0, spacing=(res, res, res))
    verts = verts + np.array([xs[0], ys[0], zs[0]])
    emit_mesh(name, [tuple(v) for v in verts], [tuple(f[::-1]) for f in faces], [0] * len(faces), ["T_Craie_falaise"], smooth=True)

arch_mesh("Etretat_Porte_d_Aval", fp.ETRETAT_ARCHE_X, 20.0, 18.0, 28.0, 8.0, 7.5, 1)
arch_mesh("Etretat_Manneporte", 935.0, 26.0, 20.0, 29.0, 10.0, 9.0, 2)
# aiguille
yc = fp.cliff_coast_y(fp.ETRETAT_AIGUILLE_X)
mb = fp.MB(); mb.cyl(fp.ETRETAT_AIGUILLE_X, yc + 27, -3.0, 26.0, 5.8, 0.6, 14, 0, True, True)
emit_mesh("Etretat_Aiguille", mb.v, mb.f, mb.m, ["T_Craie_falaise"], smooth=True)

# ------------------------------------------------------------------ arbres
S = fp.scatter_points()
trees = {}
for k, pts in S.items():
    arr = []
    for x, y, z, s in pts: arr.extend(T(x, y, z) + (s,))
    trees[k] = put(arr, "<f4")
print("trees", {k: len(v) for k, v in S.items()})

# ---------------------------------------------------------- caméra, soleil, nuages
cam = []
for k in fp.camera_keys():
    cam.append({"f": k["f"], "p": T(*k["p"]), "t": T(*k["t"]), "lens": k["lens"], "label": k["label"], "roll": k["roll"]})
clouds = [{"p": T(x, y, z), "s": (sx, sz, sy)} for x, y, z, sx, sy, sz in fp.CLOUDS]
sun = [{"f": f, "el": el, "az": az, "col": col, "k": st} for f, el, az, col, st in fp.SUN_KEYS]
dests = {
    "tour-eiffel": T(fp.EIFFEL[0], fp.EIFFEL[1], 36), "chambord": T(fp.CHAMBORD[0], fp.CHAMBORD[1] + 15, 14),
    "etretat": T(1000, fp.cliff_coast_y(1000) + 5, 14), "mont-saint-michel": T(fp.MSM[0], fp.MSM[1], 30),
    "gordes": T(fp.GORDES[0], fp.GORDES[1], 52), "verdon": T(1920, fp.verdon_y(1920), 30),
    "annecy": T(fp.ANNECY[0], fp.ANNECY[1], 45), "mont-blanc": T(fp.MONT_BLANC[0], fp.MONT_BLANC[1], fp.height(*fp.MONT_BLANC) - 60),
    "colorado": T(fp.COLORADO[0], fp.COLORADO[1], 35),
}
manifest = {"terrain": terrain, "meshes": meshes, "trees": trees, "camera": cam, "clouds": clouds, "sun": sun,
            "dests": dests, "frames": [fp.FRAME_START, fp.FRAME_END], "sea": {"z": 0.0, "rect": [780, 1580, 150, 1750]},
            "chapters": [{"id": "paris", "f": 1}, {"id": "loire", "f": 73}, {"id": "normandie", "f": 145},
                         {"id": "provence", "f": 217}, {"id": "alpes", "f": 289}]}
open(OUT + "world.bin", "wb").write(bytes(blob))
json.dump(manifest, open(OUT + "world.json", "w"), separators=(",", ":"))
print("blob MB", round(len(blob) / 1e6, 2), "json KB", round(os.path.getsize(OUT + "world.json") / 1e3), "t", round(time.time() - T0))
