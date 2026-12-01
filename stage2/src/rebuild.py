#!/usr/bin/env python3
"""Stage-2 rebuild (2026-12-01 evening):
 - construction order (industry -> temp hall -> gov -> hospitals -> roads/hyperloop -> housing -> amenities)
 - golf course redesign (two forest lobes, after reference 개성21) + rolling hills in dem2
 - city detail: brand shops & signs, street trees, street lights, lane markings, crosswalks, parked cars
Reads plan_orig.json / dem2_orig.json, writes plan.json / dem2.json."""
import json, math, random, collections
import numpy as np

random.seed(7)
P = json.load(open('plan_orig.json'))
D2 = json.load(open('dem2_orig.json'))
B, C, R, T = P['B'], P['C'], P['R'], P['T']
Z = P['zones']
CLS = P['cls']

def pip(x, z, pts):
    ins = False; n = len(pts)//2; j = n-1
    for i in range(n):
        xi, zi, xj, zj = pts[2*i], pts[2*i+1], pts[2*j], pts[2*j+1]
        if (zi > z) != (zj > z) and x < (xj-xi)*(z-zi)/(zj-zi+1e-9)+xi: ins = not ins
        j = i
    return ins
ZB = []
for zz in Z:
    xs, zs = zz['pts'][0::2], zz['pts'][1::2]; ZB.append((min(xs), max(xs), min(zs), max(zs)))
def zoneOf(x, z):
    for i, zz in enumerate(Z):
        b = ZB[i]
        if b[0] <= x <= b[1] and b[2] <= z <= b[3] and pip(x, z, zz['pts']): return i
    return -1

def Hd(D, x, z):
    nx, nz = D['nx'], D['nz']
    u = max(0, min(nx-1.001, (x-D['x0'])/(D['x1']-D['x0'])*(nx-1)))
    v = max(0, min(nz-1.001, (z-D['z0'])/(D['z1']-D['z0'])*(nz-1)))
    i, j = int(u), int(v); fu, fv = u-i, v-j; h = D['h']
    a, b, c, d = h[j*nx+i], h[j*nx+i+1], h[(j+1)*nx+i], h[(j+1)*nx+i+1]
    return ((a*(1-fu)+b*fu)*(1-fv)+(c*(1-fu)+d*fu)*fv)/2

# =====================================================================
# 1. GOLF — two forest lobes like a Korean mountain course (ref. 개성21)
# =====================================================================
G = P['golf']; ga = G['a']; gca, gsa = math.cos(ga), math.sin(ga)
def g2w(u, v): return (G['x']+u*gca-v*gsa, G['z']+u*gsa+v*gca)
def w2g(x, z): dx, dz = x-G['x'], z-G['z']; return (dx*gca+dz*gsa, -dx*gsa+dz*gca)
px = lambda a, b: [(a-370)*2.0, (b-280)*2.0]          # reference image px -> local metres
HOLES_PX = [  # tee ... green, par
 ([(170,478),(205,420),(248,372)],4), ([(255,428),(313,400),(378,372)],4), ([(392,390),(446,432)],3),
 ([(498,402),(600,441),(688,492)],5), ([(706,470),(664,424),(605,392)],4), ([(588,378),(578,322),(572,282)],3),
 ([(545,262),(458,256),(388,248)],4), ([(398,292),(478,300),(545,312)],4), ([(530,334),(400,326),(305,322)],5),
 ([(238,252),(265,203),(302,168)],4), ([(312,150),(268,152),(226,160)],3), ([(228,122),(272,104),(322,88)],4),
 ([(302,58),(194,61),(128,64)],4), ([(108,108),(88,164),(58,222)],4), ([(44,258),(60,315),(76,352)],3),
 ([(116,425),(108,303),(104,212)],5), ([(126,192),(138,138),(150,92)],4), ([(168,128),(183,263),(212,300)],5)]
LOBE_IN_PX = [(14,212),(30,96),(70,52),(112,28),(200,22),(300,30),(336,52),(350,100),(338,150),(320,180),(300,212),(262,250),(236,292),(214,330),(186,350),(160,380),(140,445),(118,452),(86,420),(52,380),(24,300)]
LOBE_OUT_PX = [(140,486),(150,440),(190,400),(232,350),(290,312),(330,290),(362,236),(400,214),(470,216),(530,226),(590,252),(612,290),(612,340),(632,372),(700,400),(738,452),(742,500),(712,520),(640,505),(570,478),(500,470),(450,462),(400,440),(352,452),(290,472),(232,490),(176,508)]
PONDS_PX = [(236,92,22,16,0.3),(214,152,10,14,0.0),(268,352,20,14,0.2),(516,266,12,10,0.0),(380,284,11,8,0.0),(514,432,9,8,0.0),(582,350,8,10,0.0)]
CLUB = px(282, 286)

holes = []
for k, (pts, par) in enumerate(HOLES_PX):
    loc = [px(*q) for q in pts]
    w = 34 if par == 3 else 42 if par == 4 else 46
    gx, gz = loc[-1]; dx, dz = loc[-1][0]-loc[-2][0], loc[-1][1]-loc[-2][1]; L = math.hypot(dx, dz); ux, uz = dx/L, dz/L
    green = [gx+ux*6, gz+uz*6, 17 if par == 3 else 15]
    tx, tz = loc[0]; dx0, dz0 = loc[1][0]-loc[0][0], loc[1][1]-loc[0][1]; L0 = math.hypot(dx0, dz0)
    tee = [tx-dx0/L0*14, tz-dz0/L0*14, math.atan2(dz0, dx0)]
    holes.append({'p': [[round(a, 1), round(b, 1)] for a, b in loc], 'w': w, 'par': par, 'tee': [round(t, 2) for t in tee], 'green': [round(g, 1) for g in green]})
bunkers = []
for k, h in enumerate(holes):
    gx, gz, gr = h['green']; p = h['p']; dx, dz = p[-1][0]-p[-2][0], p[-1][1]-p[-2][1]; L = math.hypot(dx, dz); ux, uz = dx/L, dz/L; nx_, nz_ = -uz, ux
    for s in ([-1, 1] if k % 3 else [1]):
        bunkers.append([round(gx+nx_*s*(gr+9)-ux*4, 1), round(gz+nz_*s*(gr+9)-uz*4, 1), 9, 5, round(math.atan2(uz, ux), 2)])
    if h['par'] >= 4:   # fairway bunker at the landing zone
        tot = sum(math.hypot(p[i+1][0]-p[i][0], p[i+1][1]-p[i][1]) for i in range(len(p)-1)); target = tot*0.58; acc = 0
        for i in range(len(p)-1):
            sl = math.hypot(p[i+1][0]-p[i][0], p[i+1][1]-p[i][1])
            if acc+sl >= target:
                f = (target-acc)/sl; bx, bz = p[i][0]+(p[i+1][0]-p[i][0])*f, p[i][1]+(p[i+1][1]-p[i][1])*f
                ux2, uz2 = (p[i+1][0]-p[i][0])/sl, (p[i+1][1]-p[i][1])/sl; s = 1 if k % 2 else -1
                bunkers.append([round(bx-uz2*s*(h['w']/2+4), 1), round(bz+ux2*s*(h['w']/2+4), 1), 11, 6, round(math.atan2(uz2, ux2), 2)])
                break
            acc += sl
ponds = [[*px(a, b), rx*2.0, ry*2.0, r] for a, b, rx, ry, r in PONDS_PX]
# cart paths: alongside each fairway, then green -> next tee (via clubhouse at the turn and the end)
paths = []
for k, h in enumerate(holes):
    p = h['p']; side = 1 if k % 2 == 0 else -1; off = h['w']/2+13; seq = []
    for i in range(len(p)):
        a = p[max(0, i-1)]; b = p[min(len(p)-1, i+1)]; dx, dz = b[0]-a[0], b[1]-a[1]; L = math.hypot(dx, dz)
        seq.append([round(p[i][0]-dz/L*off*side, 1), round(p[i][1]+dx/L*off*side, 1)])
    paths.append(seq)
    nxt = holes[k+1]['tee'] if k < 17 else CLUB
    if k == 8: nxt = CLUB
    paths.append([seq[-1], [round(nxt[0], 1), round(nxt[1], 1)]])
paths.append([CLUB, [round(holes[0]['tee'][0], 1), round(holes[0]['tee'][1], 1)]])
paths.append([CLUB, [round(holes[9]['tee'][0], 1), round(holes[9]['tee'][1], 1)]])
lobes = [[c for q in LOBE_IN_PX for c in px(*q)], [c for q in LOBE_OUT_PX for c in px(*q)]]
def inLobe(u, v): return any(pip(u, v, L) for L in lobes)
def segd(px_, pz_, a, b):
    dx, dz = b[0]-a[0], b[1]-a[1]; L2 = dx*dx+dz*dz or 1; t = max(0, min(1, ((px_-a[0])*dx+(pz_-a[1])*dz)/L2))
    return math.hypot(px_-a[0]-dx*t, pz_-a[1]-dz*t)
def polyd(u, v, pl): return min(segd(u, v, pl[i], pl[i+1]) for i in range(len(pl)-1))
def lobeEdgeD(u, v):
    best = 1e9
    for L in lobes:
        pts = [(L[i], L[i+1]) for i in range(0, len(L), 2)]
        for i in range(len(pts)): best = min(best, segd(u, v, pts[i], pts[(i+1) % len(pts)]))
    return best
def corridor(u, v):   # distance to the nearest playing surface edge (negative = on it)
    d = 1e9
    for h in holes:
        p = h['p']; t = h['tee']; ext = [[t[0], t[1]]]+p
        d = min(d, polyd(u, v, ext)-h['w']/2, math.hypot(u-h['green'][0], v-h['green'][1])-h['green'][2]-6)
    for q in ponds: d = min(d, math.hypot((u-q[0])/q[2], (v-q[1])/q[3])*min(q[2], q[3])-min(q[2], q[3]))
    return d
# forest trees
gtrees = []
for uu in np.arange(-760, 760, 13.0):
    for vv in np.arange(-520, 520, 13.0):
        u = uu+random.uniform(-5, 5); v = vv+random.uniform(-5, 5)
        if not inLobe(u, v): continue
        if corridor(u, v) < 9: continue
        if math.hypot(u-CLUB[0], v-CLUB[1]) < 85: continue
        if any(polyd(u, v, pl) < 5 for pl in paths): continue
        gtrees.append((u, v))
print('golf trees', len(gtrees))
# rolling hills in dem2: forest ridges between fairways, softly blended at lobe edges
nx, nz = D2['nx'], D2['nz']; hh = D2['h']
cx = (D2['x1']-D2['x0'])/(nx-1); cz = (D2['z1']-D2['z0'])/(nz-1)
changed = 0
for j in range(nz):
    zw = D2['z0']+cz*j
    if abs(zw-G['z']) > 1400: continue
    for i in range(nx):
        xw = D2['x0']+cx*i
        if abs(xw-G['x']) > 1400: continue
        u, v = w2g(xw, zw)
        if abs(u) > 900 or abs(v) > 700: continue
        inside = inLobe(u, v); e = lobeEdgeD(u, v)
        fall = 1.0 if inside else max(0.0, 1-e/140)
        if fall <= 0: continue
        cd = corridor(u, v)
        ridge = max(0.0, min(1.0, (cd+10)/70))
        roll = 0.5+0.5*math.sin(u/170+1.3)*math.cos(v/140-0.4)
        add = (5+18*ridge+7*roll)*fall
        base = hh[j*nx+i]/2
        hh[j*nx+i] = int(round((base+add)*2)); changed += 1
print('dem2 golf cells', changed)
P['golf2'] = {'x': G['x'], 'z': G['z'], 'a': ga, 'u0': -760, 'u1': 760, 'v0': -520, 'v1': 520, 'lobes': [[round(c, 1) for c in L] for L in lobes],
              'holes': holes, 'bunkers': bunkers, 'ponds': [[round(c, 2) for c in q] for q in ponds], 'paths': paths, 'club': [round(CLUB[0], 1), round(CLUB[1], 1)]}
# remove the old box fairways / greens / flags / old trees + old clubhouse
def inGolf(x, z, pad=0):
    u, v = w2g(x, z); return abs(u) < 770+pad and abs(v) < 560+pad
B[:] = [b for b in B if not (b[7] in (39, 40) or (inGolf(b[0], b[1], 90) and b[7] in (7, 22, 27)))]
for L in P['labels']:
    if L[0] == '골프 클럽하우스': L[1], L[2] = [round(c) for c in g2w(*CLUB)]
C[:] = [c for c in C if not inGolf(c[0], c[1])]
T[:] = [t for t in T if not inGolf(t[0], t[1], 20)]
H2 = lambda x, z: Hd(D2, x, z)
GT0 = (0.80, 0.95)
for k, (u, v) in enumerate(gtrees):
    x, z = g2w(u, v); T.append([round(x, 1), round(z, 1), round(random.uniform(.85, 1.35), 2), round(H2(x, z), 1), 0])
gtree_start = len(T)-len(gtrees)

# =====================================================================
# 2. CONSTRUCTION ORDER — economy first: factories -> temp hall -> gov -> hospitals -> logistics -> housing -> amenities
# =====================================================================
GOV = (4013, 11205)
IND = {4: 'n', 5: 'f', 6: 's'}
def nearest_pt(zi, ref):
    pts = Z[zi]['pts']; best = None
    for i in range(0, len(pts), 2):
        d = math.hypot(pts[i]-ref[0], pts[i+1]-ref[1])
        if best is None or d < best[0]: best = (d, pts[i], pts[i+1])
    return best[1:]
ORIG = {4: nearest_pt(4, (8644, 5212)), 6: nearest_pt(6, (9520, 14112)), 5: nearest_pt(5, (-11490, 11181)),
        0: (3626, 1559), 1: (-3428, 2161), 2: (-9940, 3780), 3: (6720, 17640), 7: (-10441, 9510), 8: (-11079, 10777)}
WIN = {'energy': (0.00, 0.22), 'ind4': (0.02, 0.26), 'ind6': (0.05, 0.29), 'ind5': (0.07, 0.31),
       'gov': (0.19, 0.37), 'hosp': (0.31, 0.46), 'trans': (0.43, 0.62), 'road_ind': (0.00, 0.12), 'road': (0.40, 0.58),
       'house': (0.55, 0.86), 'amen': (0.77, 0.97), 'tree_ind': (0.27, 0.37), 'tree': (0.84, 0.985)}
def group(cls, zi, x, z):
    if zi in (4, 5, 6): return 'ind%d' % zi
    if cls in (12, 33, 30, 32, 31): return 'energy'
    if cls == 8: return 'gov'
    if cls in (27, 28): return 'gov'
    if cls == 7: return 'gov' if zi < 0 else 'house'
    if cls in (25, 26): return 'hosp'
    if cls in (10, 11, 34, 35): return 'trans'
    if cls in (0, 3, 4, 36, 37, 16, 13, 9, 29, 24, 1): return 'house'
    return 'amen'
def origin(g, zi):
    if g.startswith('ind'): return ORIG[int(g[3:])]
    if g in ('gov', 'energy', 'road', 'hosp'): return GOV
    return ORIG.get(zi, GOV)
items = collections.defaultdict(list)   # group -> [(dist, kind, index)]
for i, b in enumerate(B):
    zi = b[10]; g = group(b[7], zi, b[0], b[1]); o = origin(g, zi)
    items[g].append((math.hypot(b[0]-o[0], b[1]-o[1])+random.uniform(0, 300), 'B', i))
for i, c in enumerate(C):
    zi = c[8]; g = group(c[5], zi, c[0], c[1]); o = origin(g, zi)
    items[g].append((math.hypot(c[0]-o[0], c[1]-o[1])+random.uniform(0, 300), 'C', i))
for i, r in enumerate(R):
    mx, mz = (r[0]+r[2])/2, (r[1]+r[3])/2; zi = zoneOf(mx, mz)
    g = 'road_ind' if zi in (4, 5, 6) else 'road'; o = ORIG[zi] if g == 'road_ind' else GOV
    items[g].append((math.hypot(mx-o[0], mz-o[1]), 'R', i))
for i, t in enumerate(T):
    if i >= gtree_start: continue
    zi = zoneOf(t[0], t[1]); g = 'tree_ind' if zi in (4, 5, 6) else 'tree'
    items[g].append((random.random(), 'T', i))
MAXD = {'B': 0.07, 'C': 0.07, 'R': 0.012}
for g, lst in items.items():
    a0, a1 = WIN[g]; lst.sort(); n = len(lst)
    for k, (d, kind, i) in enumerate(lst):
        f = k/max(1, n-1)
        if kind == 'T': T[i][4] = round(a0+(a1-a0-0.06)*f, 4); continue
        arr = {'B': B, 'C': C, 'R': R}[kind]; ti, di = {'B': (8, 9), 'C': (6, 7), 'R': (7, 8)}[kind]
        dur = min(arr[i][di] if kind != 'R' else 0.012, MAXD[kind]*(1.0 if kind != 'B' or arr[i][5] > 30 else 0.7))
        if kind == 'B' and arr[i][7] == 8 and arr[i][5] > 60: dur = 0.12            # main government tower: the long build
        dur = max(dur, 0.008); t0 = a0+(a1-a0-dur)*f
        arr[i][ti] = round(t0, 4); arr[i][di] = round(dur, 4)
for k, (u, v) in enumerate(gtrees): T[gtree_start+k][4] = round(GT0[0]+(GT0[1]-GT0[0]-0.06)*random.random(), 4)
# main 종합청사 tower must complete last in the gov window (temp hall comes down then)
gov_done = max(b[8]+b[9] for b in B if b[7] == 8)
print('gov done at TB', round(gov_done, 3))

# =====================================================================
# 3. OCCUPANCY RASTER (2 m) for city zones: buildings + roads + cylinders
# =====================================================================
RES = 2.0
class Grid:
    def __init__(s, bb, pad=60):
        s.x0, s.z0 = bb[0]-pad, bb[2]-pad; s.nx = int((bb[1]-bb[0]+2*pad)/RES)+1; s.nz = int((bb[3]-bb[2]+2*pad)/RES)+1
        s.occ = np.zeros((s.nz, s.nx), np.uint8)   # bit1 building, bit2 road, bit4 shop/tree reserve
    def rect(s, cx, cz, w, d, a, bit, pad=0):
        w += 2*pad; d += 2*pad; r = 0.5*math.hypot(w, d)
        i0 = max(0, int((cx-r-s.x0)/RES)); i1 = min(s.nx-1, int((cx+r-s.x0)/RES)+1)
        j0 = max(0, int((cz-r-s.z0)/RES)); j1 = min(s.nz-1, int((cz+r-s.z0)/RES)+1)
        if i1 < i0 or j1 < j0: return
        xs = s.x0+np.arange(i0, i1+1)*RES-cx; zs = s.z0+np.arange(j0, j1+1)*RES-cz
        X, Zm = np.meshgrid(xs, zs); ca, sa = math.cos(a), math.sin(a)
        u = X*ca+Zm*sa; v = -X*sa+Zm*ca
        m = (np.abs(u) <= w/2) & (np.abs(v) <= d/2)
        s.occ[j0:j1+1, i0:i1+1][m] |= bit
    def free(s, cx, cz, w, d, a, mask, pad=0):
        w += 2*pad; d += 2*pad; r = 0.5*math.hypot(w, d)
        i0 = int((cx-r-s.x0)/RES); i1 = int((cx+r-s.x0)/RES)+1; j0 = int((cz-r-s.z0)/RES); j1 = int((cz+r-s.z0)/RES)+1
        if i0 < 0 or j0 < 0 or i1 >= s.nx or j1 >= s.nz: return False
        xs = s.x0+np.arange(i0, i1+1)*RES-cx; zs = s.z0+np.arange(j0, j1+1)*RES-cz
        X, Zm = np.meshgrid(xs, zs); ca, sa = math.cos(a), math.sin(a)
        u = X*ca+Zm*sa; v = -X*sa+Zm*ca; m = (np.abs(u) <= w/2) & (np.abs(v) <= d/2)
        return not (s.occ[j0:j1+1, i0:i1+1][m] & mask).any()
    def at(s, x, z, mask):
        i = int((x-s.x0)/RES); j = int((z-s.z0)/RES)
        if i < 0 or j < 0 or i >= s.nx or j >= s.nz: return True
        return bool(s.occ[j, i] & mask)
CITY = [0, 1, 2, 3]
GR = {zi: Grid(ZB[zi]) for zi in CITY}
def gridFor(x, z):
    for zi in CITY:
        b = ZB[zi]
        if b[0]-50 <= x <= b[1]+50 and b[2]-50 <= z <= b[3]+50: return GR[zi]
    return None
for b in B:
    g = gridFor(b[0], b[1])
    if g and b[5] > 0.5: g.rect(b[0], b[1], b[2], b[3], b[4], 1)
for c in C:
    g = gridFor(c[0], c[1])
    if g: g.rect(c[0], c[1], c[2]*2, c[2]*2, 0, 1)
RZ = []   # (zone, road)
for r in R:
    mx, mz = (r[0]+r[2])/2, (r[1]+r[3])/2; zi = zoneOf(mx, mz); RZ.append(zi)
    g = gridFor(mx, mz)
    if g:
        L = math.hypot(r[2]-r[0], r[3]-r[1]); g.rect(mx, mz, L+r[4]*0.5, r[4], math.atan2(r[3]-r[1], r[2]-r[0]), 2)
# hyperloop pillars/guideway footprint (keep shops/trees off it)
LP = P['loop']
for k in range(len(LP)):
    a, b2 = LP[k], LP[(k+1) % len(LP)]; mx, mz = (a[0]+b2[0])/2, (a[1]+b2[1])/2; g = gridFor(mx, mz)
    if g: g.rect(mx, mz, math.hypot(b2[0]-a[0], b2[1]-a[1]), 40, math.atan2(b2[1]-a[1], b2[0]-a[0]), 2)

def ry(r, f): return r[5]+(r[6]-r[5])*f
# =====================================================================
# 4. BRAND SHOPS along city streets + signs on existing commercial podiums
# =====================================================================
BRANDS = ['올리브영', '맥도날드', 'GS25', 'CU', '세븐일레븐', '스타벅스', '파리바게뜨', '다이소', '이마트24']
WEI = [12, 9, 15, 15, 9, 12, 10, 9, 7]
P['brands'] = BRANDS
CLS.append('근린 상가')     # 41
SHOP_CLS = 41
SIGN = []     # [x, z, y_base, ang(normal yaw), w, h, brand, t0]   sign plane centre at y_base+yoff
CAR = []      # [x, z, y, ang, colorIdx, t0]
shops = []
pickB = lambda: random.choices(range(len(BRANDS)), WEI)[0]
for ri, r in enumerate(R):
    zi = RZ[ri]
    if zi not in CITY or r[4] not in (18, 34, 24): continue
    if random.random() > (0.11 if r[4] == 18 else 0.17): continue
    g = GR[zi]; L = math.hypot(r[2]-r[0], r[3]-r[1]); ux, uz = (r[2]-r[0])/L, (r[3]-r[1])/L; ang = math.atan2(uz, ux)
    side = random.choice([-1, 1]); f = random.uniform(.2, .8)
    br = pickB(); mc = BRANDS[br] == '맥도날드'
    w, d, h = (30, 22, 6.5) if mc else (random.choice([14, 16, 18, 20]), 12, random.choice([4.5, 4.5, 7.5]))
    off = r[4]/2+5+d/2
    cx = r[0]+ux*L*f-uz*off*side; cz = r[1]+uz*L*f+ux*off*side
    lotw = 26 if mc else 0
    if not g.free(cx, cz, w+lotw*2, d, ang, 1 | 2 | 4, pad=3): continue
    g.rect(cx, cz, w+lotw*2+8, d+8, ang, 4)
    base = ry(r, f)
    t0 = round(random.uniform(0.80, 0.93), 4)
    B.append([round(cx, 1), round(cz, 1), w, d, round(ang, 4), h, round(base, 1), SHOP_CLS, t0, 0.03, zi, br])
    # sign on the facade facing the road: normal points toward road = -side*(-uz, ux)
    nx_, nz_ = uz*side, -ux*side
    sx, sz = cx+nx_*(d/2+0.35), cz+nz_*(d/2+0.35)
    SIGN.append([round(sx, 2), round(sz, 2), round(base, 2), round(math.atan2(nz_, nx_), 4), round(w*0.82, 1), 2.4 if not mc else 3.2, br, round(t0+0.03, 4), 0, round(h-1.2, 2)])
    if mc:   # drive-thru pylon sign + parking lot cars
        plx, plz = cx+nx_*(d/2+3)+ux*(w/2+2), cz+nz_*(d/2+3)+uz*(w/2+2)
        SIGN.append([round(plx, 2), round(plz, 2), round(base, 2), round(math.atan2(nz_, nx_), 4), 6, 4, br, round(t0+0.03, 4), 1, 9])
        for s2 in (-1, 1):
            for k in range(6):
                lx = cx+ux*s2*(w/2+lotw/2)+ux*(-11+k*4.4)*0 + (-uz)*0
                along = s2*(w/2+5+(k % 3)*7.5); across = -d/2+5+(k//3)*9
                px2 = cx+ux*along+nx_*across*-1; pz2 = cz+uz*along+nz_*across*-1
                if random.random() < 0.75: CAR.append([round(px2, 2), round(pz2, 2), round(base, 2), round(ang+math.pi/2, 3), random.randrange(8), 0.9])
    else:
        for k in range(random.randint(0, 2)):   # a car or two out front
            along = random.uniform(-w/2+2, w/2-2); px2 = cx+ux*along+nx_*(d/2+3.5); pz2 = cz+uz*along+nz_*(d/2+3.5)
            CAR.append([round(px2, 2), round(pz2, 2), round(base, 2), round(ang+math.pi/2, 3), random.randrange(8), 0.9])
    shops.append(BRANDS[br])
print('shops', len(shops), collections.Counter(shops))
# signs on existing commercial podiums (cls 2) in city zones: 2-3 brands each on the long faces
nsig = 0
for b in B:
    if b[7] != 2 or b[10] not in CITY: continue
    ca, sa = math.cos(b[4]), math.sin(b[4])
    for s in (-1, 1):
        n = 2 if b[2] > 50 else 1
        for k in range(n):
            br = pickB(); along = (k-(n-1)/2)*b[2]/n
            nx_, nz_ = -sa*s, ca*s
            x = b[0]+ca*along+nx_*(b[3]/2+0.4); z = b[1]+sa*along+nz_*(b[3]/2+0.4)
            SIGN.append([round(x, 2), round(z, 2), round(b[6], 2), round(math.atan2(nz_, nx_), 4), round(min(16, b[2]/n*0.7), 1), 2.6, br, round(b[8]+b[9], 4), 0, round(min(b[5], 8)-1.5, 2)]); nsig += 1
print('podium signs', nsig, 'signs total', len(SIGN))

# =====================================================================
# 5. STREET DETAIL: trees, lights, markings, crosswalks, parked cars
# =====================================================================
LIGHT = []   # [x, z, y, ang(toward road), t0]
MARK = []    # [x1, z1, y1, x2, z2, y2, width, colorIdx(0 white,1 yellow), t0]
STREE = 0
for ri, r in enumerate(R):
    zi = RZ[ri]; w = r[4]
    L = math.hypot(r[2]-r[0], r[3]-r[1])
    if L < 1: continue
    ux, uz = (r[2]-r[0])/L, (r[3]-r[1])/L; nx_, nz_ = -uz, ux
    city = zi in CITY; main = zi == -1 and w >= 20
    tdone = r[7]+r[8]
    # lane markings on wide roads
    if (city and w >= 24) or main:
        for o in (-0.25, 0.25):
            MARK.append([round(r[0]+nx_*o, 2), round(r[1]+nz_*o, 2), r[5], round(r[2]+nx_*o, 2), round(r[3]+nz_*o, 2), r[6], 0.22, 1, round(tdone, 4)])
        lanes = int((w/2-1.5)//3.5)
        for ln in range(1, lanes):
            for s in (-1, 1):
                o = s*ln*3.5
                k = 0.0
                while k+3 <= L:
                    f0, f1 = k/L, (k+3)/L
                    MARK.append([round(r[0]+ux*k+nx_*o, 2), round(r[1]+uz*k+nz_*o, 2), round(ry(r, f0), 2), round(r[0]+ux*(k+3)+nx_*o, 2), round(r[1]+uz*(k+3)+nz_*o, 2), round(ry(r, f1), 2), 0.18, 0, round(tdone, 4)])
                    k += 12
    # street lights
    if (city and w >= 18) or main:
        step = 42 if w >= 24 else 55
        k = random.uniform(0, step)
        while k < L:
            f = k/L
            for s in ((-1, 1) if w >= 24 else ((ri % 2)*2-1,)):
                x = r[0]+ux*k+nx_*s*(w/2+1.6); z = r[1]+uz*k+nz_*s*(w/2+1.6)
                g = gridFor(x, z)
                if g and g.at(x, z, 1): continue
                LIGHT.append([round(x, 2), round(z, 2), round(ry(r, f), 2), round(math.atan2(-nz_*s, -nx_*s), 3), round(tdone, 4)])
            k += step
    # street trees on the sidewalk + parked cars on minor streets
    if city and w in (18, 34, 24):
        step = 13 if w >= 24 else 22
        k = random.uniform(0, step)
        while k < L:
            f = k/L
            for s in (-1, 1):
                x = r[0]+ux*k+nx_*s*(w/2+3.2); z = r[1]+uz*k+nz_*s*(w/2+3.2); g = GR[zi]
                if g.at(x, z, 1 | 2 | 4) or not g.free(x, z, 3, 3, 0, 1 | 4): continue
                T.append([round(x, 1), round(z, 1), round(random.uniform(.45, .6), 2), round(ry(r, f), 1), round(random.uniform(0.86, 0.93), 4)]); STREE += 1
            k += step
        if w == 18:
            k = random.uniform(2, 8); s = 1 if ri % 3 else -1
            while k < L-3:
                if random.random() < 0.5:
                    f = k/L; x = r[0]+ux*k+nx_*s*(w/2-1.7); z = r[1]+uz*k+nz_*s*(w/2-1.7)
                    CAR.append([round(x, 2), round(z, 2), round(ry(r, f), 2), round(math.atan2(uz, ux), 3), random.randrange(8), round(random.uniform(0.88, 0.98), 4)])
                k += 6.6
print('street trees', STREE, 'lights', len(LIGHT), 'marks', len(MARK))
# crosswalks where a wide city road crosses another city road
def segx(a, b):
    (x1, z1, x2, z2), (x3, z3, x4, z4) = a, b
    d = (x2-x1)*(z4-z3)-(z2-z1)*(x4-x3)
    if abs(d) < 1e-6: return None
    t = ((x3-x1)*(z4-z3)-(z3-z1)*(x4-x3))/d; u = ((x3-x1)*(z2-z1)-(z3-z1)*(x2-x1))/d
    if 0 <= t <= 1 and 0 <= u <= 1: return t, u
    return None
cell = collections.defaultdict(list)
cityR = [i for i, r in enumerate(R) if RZ[i] in CITY and r[4] >= 18]
for i in cityR:
    r = R[i]
    for cxk in {(int(r[0]//100), int(r[1]//100)), (int(r[2]//100), int(r[3]//100))}: cell[cxk].append(i)
done = set(); ncw = 0
for key, lst in cell.items():
    for a in range(len(lst)):
        for b_ in range(a+1, len(lst)):
            i, j = lst[a], lst[b_]
            if (i, j) in done: continue
            done.add((i, j)); ri_, rj = R[i], R[j]
            if abs(i-j) <= 1: continue
            res = segx(ri_[:4], rj[:4])
            if not res: continue
            for (rr, oo, t) in ((ri_, rj, res[0]), (rj, ri_, res[1])):
                if rr[4] < 24 and oo[4] < 24: continue
                L = math.hypot(rr[2]-rr[0], rr[3]-rr[1]); ux, uz = (rr[2]-rr[0])/L, (rr[3]-rr[1])/L; nx_, nz_ = -uz, ux
                # angle between roads: skip shallow merges
                Lo = math.hypot(oo[2]-oo[0], oo[3]-oo[1]); cosang = abs(ux*(oo[2]-oo[0])/Lo+uz*(oo[3]-oo[1])/Lo)
                if cosang > 0.6: continue
                cxp, czp = rr[0]+ux*L*t, rr[1]+uz*L*t; y = ry(rr, t); tdone = max(rr[7]+rr[8], oo[7]+oo[8])
                for s in (-1, 1):
                    dist = oo[4]/2+3.5
                    bx, bz = cxp+ux*s*dist, czp+uz*s*dist
                    nstr = int(rr[4]/1.7)
                    for q in range(nstr):
                        o = -rr[4]/2+1.0+q*1.7
                        x1, z1 = bx+nx_*o-ux*2, bz+nz_*o-uz*2; x2, z2 = bx+nx_*o+ux*2, bz+nz_*o+uz*2
                        MARK.append([round(x1, 2), round(z1, 2), round(y, 2), round(x2, 2), round(z2, 2), round(y, 2), 0.8, 0, round(tdone, 4)])
                    ncw += 1
print('crosswalks', ncw, 'marks total', len(MARK))
# parked cars in flat parking lots
for b in B:
    if b[7] != 18 or b[5] > 2.5 or b[2]*b[3] > 45000: continue
    ca, sa = math.cos(b[4]), math.sin(b[4]); rows = max(1, int(b[3]//7)); cols = max(1, int(b[2]//2.8))
    for rr in range(rows):
        for cc in range(cols):
            if random.random() < 0.38: continue
            u = -b[2]/2+1.4+cc*2.8; v = -b[3]/2+3.5+rr*7
            CAR.append([round(b[0]+u*ca-v*sa, 2), round(b[1]+u*sa+v*ca, 2), round(b[6]+b[5], 2), round(b[4]+math.pi/2, 3), random.randrange(8), round(max(0.9, b[8]+b[9]), 4)])
print('cars', len(CAR))

# temporary government building: a free patch close to the 종합청사 site
best = None
for rr_ in range(300, 1200, 50):
    for k in range(24):
        a = k/24*math.pi*2; x, z = GOV[0]+math.cos(a)*rr_, GOV[1]+math.sin(a)*rr_
        ok = all(not (abs(b[0]-x) < 160 and abs(b[1]-z) < 160) for b in B if abs(b[0]-x) < 400 and abs(b[1]-z) < 400)
        ok = ok and all(not (abs((r[0]+r[2])/2-x) < 110 and abs((r[1]+r[3])/2-z) < 110) for r in R if abs(r[0]-x) < 300 and abs(r[1]-z) < 300)
        if ok and zoneOf(x, z) < 0:
            best = (x, z); break
    if best: break
print('temp hall at', best)
P['tmphall'] = {'x': round(best[0], 1), 'z': round(best[1], 1), 'a': 0.35, 't0': 0.0, 'dur': 0.025, 'end': round(gov_done+0.005, 4)}
P['labels'].append(['임시 청사 (공사 기간 행정본부)', round(best[0], 1), round(best[1], 1)])

# sort detail arrays by reveal time so the page can reveal them with a single count
SIGN.sort(key=lambda s: s[7]); CAR.sort(key=lambda c: c[5]); LIGHT.sort(key=lambda l: l[4]); MARK.sort(key=lambda m: m[8])
P['SIGN'] = SIGN; P['CAR'] = CAR; P['LIGHT'] = LIGHT; P['MARK'] = MARK
P['timeline'] = {'y0': 2027, 'months': 36}
# theme & JS-side schedules
P['theme']['t0'] = 0.78; P['theme']['dur'] = 0.19
P['bridge']['t0'] = 0.43; P['bridge']['dur'] = 0.16
P['airport']['t0'] = 0.45; P['airport']['dur'] = 0.12
P['port']['t0'] = 0.45; P['port']['dur'] = 0.12
P['hl'] = [0.43, 0.15]
P['v'] = 2
json.dump(P, open('plan.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(D2, open('dem2.json', 'w'), separators=(',', ':'))
print('trees total', len(T), 'B', len(B), 'C', len(C))
