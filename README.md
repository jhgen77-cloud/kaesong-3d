# 개성시 3D 모형 (kaesong-3d)

송악산·개성 시가지에서 판문점, 한강·임진강 하구까지(북위 37.73°~38.06°, 동경 126.38°~126.82°, 약 39 × 37 km)를 실제 지형 위에 올린 3D 도시 모형입니다.

- **공개 뷰어:** https://jhgen77-cloud.github.io/kaesong-3d/ — 로그인 없이 PC·휴대폰에서 바로 열림
- 건물 25,454동, 도로 약 5,500 km, 명소 27곳
- 기능: 명소로 이동, 건물 클릭 정보(종류·면적·높이·해발), 건물/지형 높이 배율, 낮/밤 모형

## 폴더 구조

```
index.html            공개용 단일 파일 뷰어 (build_viewer.py가 생성, 데이터·three.js 내장, 오프라인 동작)
web/index.html        뷰어 소스 (데이터를 ../data에서 불러옴, 개발용)
data/city.json        건물·도로·하천·토지이용·명소 (가공본)
data/dem.json         지형 격자(약 60 m, 0.5 m 단위) + 수면 마스크(PNG)
scripts/prep.py       원본 OSM + 지형 → data/*.json
scripts/build_viewer.py  web + data → index.html
scripts/export_glb.py    data → GLB(실제 크기 1:1) + 건물 GeoJSON
```

## 개발

```bash
pip install numpy tifffile imagecodecs pillow mapbox_earcut pygltflib
python3 -m http.server 8000        # http://localhost:8000/web/ 에서 소스 버전 확인
python3 scripts/build_viewer.py    # 수정 후 공개용 index.html 다시 만들기
python3 scripts/export_glb.py data/city.json data/dem.json out/   # GLB·GeoJSON 내보내기
```

web/index.html을 고친 뒤 build_viewer.py를 돌려 index.html을 갱신하고 push하면 공개 뷰어에 반영됩니다.

## 원본 데이터 다시 받기 (저장소에는 넣지 않음, raw/ 폴더 권장)

**1. 지형: Copernicus DEM GLO-30 (두 타일)**
- https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N37_00_E126_00_DEM/Copernicus_DSM_COG_10_N37_00_E126_00_DEM.tif
- https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N38_00_E126_00_DEM/Copernicus_DSM_COG_10_N38_00_E126_00_DEM.tif

**2. 지도: OpenStreetMap (https://overpass-turbo.eu → 내보내기 → Overpass API에서 직접 가져온 원본 데이터)**

```
[out:json][timeout:600][maxsize:1073741824];
(
  way["building"](37.73,126.38,38.06,126.82);
  way["highway"]["highway"!~"footway|path|steps|pedestrian|cycleway"](37.73,126.38,38.06,126.82);
  way["waterway"](37.73,126.38,38.06,126.82);
  way["natural"~"water|wood|wetland|scrub|grassland|beach"](37.73,126.38,38.06,126.82);
  way["landuse"](37.73,126.38,38.06,126.82);
  way["leisure"~"park|pitch|golf_course"](37.73,126.38,38.06,126.82);
);
out geom;
```

**3. 가공**
```bash
python3 scripts/prep.py raw/osm.json raw/N37.tif raw/N38.tif data
```
(OSM 파일을 여러 개로 나눠 받았으면 쉼표로 이어서: `raw/a.json,raw/b.json`)

## 좌표계

- 원점: 북위 37.970°, 동경 126.555°, 해발 0 m / 단위: 미터
- +X 동쪽, +Y 위, +Z 남쪽 (-Z = 북쪽, glTF·three.js 기본)
- 경위도 변환: lon = 126.555 + X / 87,776.6, lat = 37.970 − Z / 110,540

## 데이터 출처와 한계

- 건물·도로·하천·토지이용: © OpenStreetMap 기여자, ODbL 라이선스 (2026-11-28 추출)
- 지형: Copernicus DEM GLO-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA
- 건물 높이: 높이·층수 정보가 있는 약 1,900동 외에는 바닥 면적으로 추정. 지붕은 모두 평지붕.
- 지형은 지표면(DSM) 데이터라 숲 지역은 실제 땅보다 수 m 높게 나올 수 있음
- 산지 색은 지형 경사·고도로 판별, 수면은 지형 데이터의 평탄한 저지대로 판별

## 2단계 — 신도시 건설 과정 (`stage2/`)

1단계 원본(위 뷰어)은 그대로 두고, 그 위에 개성특별행정구 재설계와 약 5분짜리 건설 과정(2027.01 → 2029.12)을 얹은 버전입니다.

- 보기: `python3 -m http.server 8000` 후 http://localhost:8000/stage2/ (GitHub Pages에서는 `/kaesong-3d/stage2/`)
- ▶ 착공: 부지 조성 → ① 공단·발전소 → ② 공공청사 → ③ 병원 → ④ 도로·하이퍼루프·공항·항만 → ⑤ 아파트·대학 → ⑥ 상권·위락 순서로 지어지고, 끝에 전체 전경
- 연출 카메라, 공사 현장(중장비·공사 차량·인부), 배경 음악(Web Audio로 실시간 생성, 음원 파일 없음)

```
stage2/index.html        2단계 뷰어 (three.js는 CDN, 데이터는 아래 파일과 ../data 를 불러옴)
stage2/plan.json         재설계 전체 — 건물·도로·나무·골프장·간판·가로등·차선·명소 이름
stage2/dem2.json         부지 조성 뒤 지형
stage2/src/rebuild.py    plan_orig.json + dem2_orig.json → plan.json + dem2.json (공정 순서·골프장·거리 디테일 생성)
```

공정표(시기·속도)와 자막은 `stage2/index.html`이 불러올 때 계산합니다(`retime()`).
