"""Usage from repo root: python3 scripts/export_glb.py data/city.json data/dem.json out/
Export the Kaesong model to GLB (real scale, metres, Y-up) + buildings GeoJSON.
Usage: python3 export_glb.py city.json dem.json outdir
Local frame: origin 37.970N 126.555E at sea level; +X east, +Y up, +Z south (glTF default, -Z = north).
"""
import json, math, sys, io, base64, os
import numpy as np
import mapbox_earcut as earcut
import pygltflib as G
from PIL import Image, ImageDraw

city_p, dem_p, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
city = json.load(open(city_p)); dem = json.load(open(dem_p))
LAT0, LON0 = 37.970, 126.555
kx = 111320 * math.cos(math.radians(LAT0)); ky = 110540
nx, nz = dem['nx'], dem['nz']; x0, x1, z0, z1 = dem['x0'], dem['x1'], dem['z0'], dem['z1']
Hg = np.array(dem['h'], dtype=np.float32).reshape(nz, nx) / 2.0

def H(x, z):
    u = np.clip((np.asarray(x) - x0) / (x1 - x0) * (nx - 1), 0, nx - 1.001)
    v = np.clip((np.asarray(z) - z0) / (z1 - z0) * (nz - 1), 0, nz - 1.001)
    i = np.floor(u).astype(int); j = np.floor(v).astype(int); fu = u - i; fv = v - j
    a = Hg[j, i]; b = Hg[j, i + 1]; c = Hg[j + 1, i]; d = Hg[j + 1, i + 1]
    return (a * (1 - fu) + b * fu) * (1 - fv) + (c * (1 - fu) + d * fu) * fv

# ---------------- glTF helpers ----------------
blob = bytearray(); gl = G.GLTF2(asset=G.Asset(generator='Claude - Kaesong model'))
gl.scene = 0; gl.scenes = [G.Scene(nodes=[])]
def add_view(data, target=None):
    while len(blob) % 4: blob.append(0)
    off = len(blob); blob.extend(data)
    gl.bufferViews.append(G.BufferView(buffer=0, byteOffset=off, byteLength=len(data), target=target))
    return len(gl.bufferViews) - 1
def acc(arr, kind, target=G.ARRAY_BUFFER, minmax=False):
    arr = np.ascontiguousarray(arr)
    ct = {np.float32: G.FLOAT, np.uint32: G.UNSIGNED_INT}[arr.dtype.type]
    v = add_view(arr.tobytes(), target)
    a = G.Accessor(bufferView=v, componentType=ct, count=len(arr), type=kind)
    if minmax: a.min = arr.min(axis=0).tolist(); a.max = arr.max(axis=0).tolist()
    gl.accessors.append(a); return len(gl.accessors) - 1
def material(name, rgb, tex=None, double=False):
    pbr = G.PbrMetallicRoughness(baseColorFactor=[*rgb, 1], metallicFactor=0, roughnessFactor=0.95)
    if tex is not None: pbr.baseColorTexture = G.TextureInfo(index=tex)
    gl.materials.append(G.Material(name=name, pbrMetallicRoughness=pbr, doubleSided=double))
    return len(gl.materials) - 1
def prim(P, N, I, mat, UV=None):
    attrs = G.Attributes(POSITION=acc(P.astype(np.float32), G.VEC3, minmax=True), NORMAL=acc(N.astype(np.float32), G.VEC3))
    if UV is not None: attrs.TEXCOORD_0 = acc(UV.astype(np.float32), G.VEC2)
    return G.Primitive(attributes=attrs, indices=acc(I.astype(np.uint32).ravel(), G.SCALAR, G.ELEMENT_ARRAY_BUFFER), material=mat)
def node(name, prims, parent_list, extras=None):
    gl.meshes.append(G.Mesh(name=name, primitives=prims))
    gl.nodes.append(G.Node(name=name, mesh=len(gl.meshes) - 1, extras=extras or {}))
    parent_list.append(len(gl.nodes) - 1)
def group(name, extras=None):
    gl.nodes.append(G.Node(name=name, children=[], extras=extras or {}))
    gl.scenes[0].nodes.append(len(gl.nodes) - 1)
    return gl.nodes[-1].children

# ---------------- terrain + baked map texture ----------------
W = 4096; Ht = round(W * (z1 - z0) / (x1 - x0))
img = Image.new('RGB', (W, Ht), (184, 189, 194)); dr = ImageDraw.Draw(img)
LCOL = [(178,186,176),(163,181,166),(125,153,135),(161,171,166),(191,194,199),(184,184,191),(128,161,189),(153,179,161),(161,179,161),(143,168,171)]
sx = W / (x1 - x0); sz = Ht / (z1 - z0)
pt = lambda c: [((c[i] - x0) * sx, (c[i + 1] - z0) * sz) for i in range(0, len(c), 2)]
for c, k in city['l']:
    if k != 6 and len(c) >= 6: dr.polygon(pt(c), fill=LCOL[k])
wm = Image.open(io.BytesIO(base64.b64decode(dem['water'].split(',')[1]))).split()[-1].resize((W, Ht), Image.BILINEAR)
img.paste(Image.new('RGB', (W, Ht), LCOL[6]), (0, 0), wm.point(lambda a: 255 if a > 110 else 0))
for c, k in city['l']:
    if k == 6 and len(c) >= 6: dr.polygon(pt(c), fill=LCOL[6])
for c, w in city['w']:
    if len(c) >= 4: dr.line(pt(c), fill=LCOL[6], width=max(1, round(w * sx)))
tb = io.BytesIO(); img.save(tb, 'PNG', optimize=True); img.save(os.path.join(out, 'kaesong_map_texture.png'))
gl.images.append(G.Image(bufferView=add_view(tb.getvalue()), mimeType='image/png'))
gl.samplers.append(G.Sampler(magFilter=G.LINEAR, minFilter=G.LINEAR_MIPMAP_LINEAR))
gl.textures.append(G.Texture(source=0, sampler=0))
m_ter = material('terrain', (1, 1, 1), tex=0)
gx = np.linspace(x0, x1, nx); gz = np.linspace(z0, z1, nz)
XX, ZZ = np.meshgrid(gx, gz)
P = np.stack([XX, Hg, ZZ], -1).reshape(-1, 3)
UV = np.stack([(XX - x0) / (x1 - x0), (ZZ - z0) / (z1 - z0)], -1).reshape(-1, 2)
idx = np.arange(nx * nz).reshape(nz, nx); a = idx[:-1, :-1]; b = a + 1; c = a + nx; d = c + 1
I = np.stack([a, c, b, b, c, d], -1).reshape(-1, 3)
dzx = np.gradient(Hg, gx, axis=1); dzz = np.gradient(Hg, gz, axis=0)
Nn = np.stack([-dzx, np.ones_like(Hg), -dzz], -1); Nn /= np.linalg.norm(Nn, axis=-1, keepdims=True)
node('terrain', [prim(P, Nn.reshape(-1, 3), I, m_ter, UV)], group('Terrain', {'source': 'Copernicus DEM GLO-30 (DSM)', 'vertical_scale': 1}))

# ---------------- roads (draped ribbons) ----------------
def ribbons(lst, lift):
    Ps, Is = [], []; n = 0
    for c, w, *_ in lst:
        for i in range(0, len(c) - 3, 2):
            ax, az, bx, bz = c[i], c[i + 1], c[i + 2], c[i + 3]; L = math.hypot(bx - ax, bz - az)
            if L < 0.1: continue
            ux, uz = (bx - ax) / L, (bz - az) / L; ox, oz = -uz * w / 2, ux * w / 2
            k = max(1, math.ceil(L / 30)); t = np.linspace(0, L, k + 1); t[0] -= w / 2; t[-1] += w / 2
            px, pz = ax + ux * t, az + uz * t; hy = H(px, pz) + lift
            left = np.stack([px + ox, hy, pz + oz], -1); right = np.stack([px - ox, hy, pz - oz], -1)
            Ps.append(np.concatenate([left, right]))
            j = np.arange(k); m = k + 1
            Is.append(np.stack([n + j, n + m + j, n + j + 1, n + j + 1, n + m + j, n + m + j + 1], -1).reshape(-1, 3)); n += 2 * m
    P = np.concatenate(Ps); return P, np.tile([0, 1, 0], (len(P), 1)), np.concatenate(Is)
rg = group('Roads', {'source': 'OpenStreetMap'})
node('roads_major', [prim(*ribbons([r for r in city['r'] if r[2]], 1.2), material('road_major', (0.97, 0.97, 0.98), double=True))], rg)
node('roads_minor', [prim(*ribbons([r for r in city['r'] if not r[2]], 1.0), material('road_minor', (0.90, 0.91, 0.93), double=True))], rg)

# ---------------- buildings (grouped in 1 km tiles, one primitive per type) ----------------
TYPES = ['general', 'school', 'greenhouse', 'industrial', 'station', 'heritage']
BCOL = [(0.84, 0.85, 0.87), (0.80, 0.81, 0.84), (0.76, 0.82, 0.80), (0.76, 0.77, 0.79), (0.80, 0.80, 0.83), (0.74, 0.24, 0.20)]
m_b = [material('building_' + t, BCOL[i]) for i, t in enumerate(TYPES)]
tiles = {}; feats = []
for bi, b in enumerate(city['b']):
    c = np.array(b[0], dtype=np.float64).reshape(-1, 2); h, cat = b[1], b[2]; name = b[3] if len(b) > 3 else None
    keep = np.linalg.norm(c - np.roll(c, -1, axis=0), axis=1) > 0.01; c = c[keep]
    if len(c) < 3: continue
    gh = H(c[:, 0], c[:, 1]); base = float(gh.min())
    area2 = np.sum(c[:, 0] * np.roll(c[:, 1], -1) - np.roll(c[:, 0], -1) * c[:, 1])
    if area2 < 0: c = c[::-1]  # make CCW in (x,z) -> outward normal (dz,-dx)
    n = len(c); top = base + h; bot = base - 2
    nxt = np.roll(c, -1, axis=0); e = nxt - c; L = np.linalg.norm(e, axis=1, keepdims=True) + 1e-9
    nrm = np.stack([e[:, 1] / L[:, 0], np.zeros(n), -e[:, 0] / L[:, 0]], -1)
    wall = np.stack([np.c_[c[:, 0], np.full(n, bot), c[:, 1]], np.c_[nxt[:, 0], np.full(n, bot), nxt[:, 1]],
                     np.c_[nxt[:, 0], np.full(n, top), nxt[:, 1]], np.c_[c[:, 0], np.full(n, top), c[:, 1]]], 1).reshape(-1, 3)
    wn = np.repeat(nrm, 4, axis=0); o = np.arange(n) * 4
    wi = np.stack([o, o + 2, o + 1, o, o + 3, o + 2], -1).reshape(-1, 3)
    # check winding against normal once, flip if needed
    t0 = wall[wi[0]]; cr = np.cross(t0[1] - t0[0], t0[2] - t0[0])
    if np.dot(cr, wn[0]) < 0: wi = wi[:, [0, 2, 1]]
    tri = np.array(earcut.triangulate_float64(c, np.array([n], dtype=np.uint32))).reshape(-1, 3)
    roof = np.c_[c[:, 0], np.full(n, top), c[:, 1]]
    if len(tri):
        t0 = roof[tri[0]]; cr = np.cross(t0[1] - t0[0], t0[2] - t0[0])
        if cr[1] < 0: tri = tri[:, [0, 2, 1]]
    P = np.concatenate([wall, roof]); N = np.concatenate([wn, np.tile([0, 1, 0], (n, 1))]); I = np.concatenate([wi, tri + 4 * n])
    cx, cz = c[:, 0].mean(), c[:, 1].mean(); key = (int(cx // 1000), int(cz // 1000))
    t = tiles.setdefault(key, {}).setdefault(cat, [[], [], [], 0])
    t[0].append(P); t[1].append(N); t[2].append(I + t[3]); t[3] += len(P)
    ring = [[round(x / kx + LON0, 7), round(-z / ky + LAT0, 7)] for x, z in c]; ring.append(ring[0])
    feats.append({'type': 'Feature', 'geometry': {'type': 'Polygon', 'coordinates': [ring]},
                  'properties': {'name': name, 'type': TYPES[cat], 'height_m': h, 'height_estimated': True,
                                 'ground_elev_m': round(base, 1), 'footprint_m2': round(abs(area2) / 2, 1)}})
bg = group('Buildings', {'source': 'OpenStreetMap footprints; heights mostly estimated from footprint area',
                         'tiles': '1 km grid; Blender: Edit > Separate > By Loose Parts for single buildings'})
for (tx, tz), cats in sorted(tiles.items()):
    prims = [prim(np.concatenate(v[0]), np.concatenate(v[1]), np.concatenate(v[2]), m_b[cat]) for cat, v in sorted(cats.items())]
    node(f'buildings_E{tx:+d}_S{tz:+d}', prims, bg, {'tile_origin_m': [tx * 1000, tz * 1000]})

gl.buffers = [G.Buffer(byteLength=len(blob))]
gl.set_binary_blob(bytes(blob))
gl.extras = {'crs': 'local ENU metres', 'origin_lat': LAT0, 'origin_lon': LON0, 'axes': '+X east, +Y up, +Z south',
             'data': '© OpenStreetMap contributors (ODbL); Copernicus DEM GLO-30 © ESA/DLR/Airbus'}
gl.save_binary(os.path.join(out, 'kaesong_model.glb'))
json.dump({'type': 'FeatureCollection', 'features': feats}, open(os.path.join(out, 'kaesong_buildings.geojson'), 'w'), ensure_ascii=False)
print('buildings', len(feats), 'tiles', len(tiles), 'glb MB', round(os.path.getsize(os.path.join(out, 'kaesong_model.glb')) / 1e6, 1))
