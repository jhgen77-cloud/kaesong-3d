"""web/index.html + data/*.json + three.js -> one self-contained index.html (works offline, double-click).
Usage: python3 scripts/build_viewer.py [out=index.html]
Needs three@0.147.0 (npm i three@0.147.0) or downloads it from jsdelivr.
"""
import os, sys, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'index.html')
CDN = 'https://cdn.jsdelivr.net/npm/three@0.147.0/'
def lib(rel):
    local = os.path.join(ROOT, 'node_modules', 'three', rel)
    if os.path.exists(local): return open(local, encoding='utf-8').read()
    return urllib.request.urlopen(CDN + rel).read().decode('utf-8')
html = open(os.path.join(ROOT, 'web', 'index.html'), encoding='utf-8').read()
tags = (f'<script src="{CDN}build/three.min.js"></script>\n'
        f'<script src="{CDN}examples/js/controls/OrbitControls.js"></script>')
assert tags in html, 'script tags changed in web/index.html'
city = open(os.path.join(ROOT, 'data', 'city.json'), encoding='utf-8').read()
dem = open(os.path.join(ROOT, 'data', 'dem.json'), encoding='utf-8').read()
inline = (f'<script>{lib("build/three.min.js")}</script>\n<script>{lib("examples/js/controls/OrbitControls.js")}</script>\n'
          f'<script>window.CITY={city};window.DEM={dem};</script>')
html = html.replace(tags, inline)
load = "Promise.all([fetch('../data/city.json').then(r=>r.json()),fetch('../data/dem.json').then(r=>r.json())])"
assert load in html
html = html.replace(load, "Promise.resolve([window.CITY,window.DEM])")
open(OUT, 'w', encoding='utf-8').write(html)
print('wrote', OUT, round(os.path.getsize(OUT) / 1e6, 1), 'MB')
