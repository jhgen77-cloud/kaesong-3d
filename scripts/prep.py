"""OSM JSON(s) + Copernicus DEM tiles -> data/city.json, data/dem.json
Usage: python3 scripts/prep.py osm1.json[,osm2.json] N37_tile.tif N38_tile.tif [outdir]
"""
import json,math,sys,hashlib,tifffile,numpy as np,io,base64,os
from PIL import Image
from numpy.lib.stride_tricks import sliding_window_view as sw
OUT=sys.argv[4] if len(sys.argv)>4 else 'data'
S,N,W,E=37.73,38.06,126.38,126.82
LAT0,LON0=37.970,126.555
kx=111320*math.cos(math.radians(LAT0)); ky=110540
X=lambda lon:(lon-LON0)*kx; Z=lambda lat:-(lat-LAT0)*ky
d={'elements':[]};seen=set()
for f in sys.argv[1].split(','):
    for e in json.load(open(f))['elements']:
        if e['id'] not in seen: seen.add(e['id']);d['elements'].append(e)
def flat(g): 
    o=[]
    for p in g: o+=[round(X(p['lon']),1),round(Z(p['lat']),1)]
    return o
def area(c):
    a=0
    for i in range(0,len(c),2):
        j=(i+2)%len(c); a+=c[i]*c[j+1]-c[j]*c[i+1]
    return abs(a)/2
def num(v):
    try: return float(str(v).split()[0].replace('m',''))
    except: return None
RW={'motorway':14,'motorway_link':7,'trunk':12,'trunk_link':7,'primary':11,'primary_link':7,'secondary':9,'secondary_link':6,'tertiary':7,'tertiary_link':5,'unclassified':5,'residential':4.5,'service':3,'living_street':4,'track':2.5,'road':4}
MAJ={'motorway','motorway_link','trunk','trunk_link','primary','primary_link','secondary','secondary_link'}
LC={'farmland':0,'farmyard':0,'meadow':1,'grass':1,'grassland':1,'scrub':1,'wood':2,'forest':2,'park':1,'cemetery':3,'residential':4,'industrial':5,'commercial':4,'retail':4,'water':6,'basin':6,'reservoir':6,'pitch':7,'stadium':7,'golf_course':7,'railway':5,'orchard':8,'garden':1,'construction':5,'military':5,'quarry':5,'wetland':9,'beach':9,'religious':4,'greenhouse_horticulture':0,'aquaculture':6,'salt_pond':6,'brownfield':5,'education':4,'plant_nursery':0}
B=[];R=[];L=[];Wt=[];named={}
x0,x1,z0,z1=X(W),X(E),Z(N),Z(S)
for e in d['elements']:
    t=e.get('tags',{}); g=e.get('geometry')
    if not g or len(g)<2: continue
    c=flat(g); closed=g[0]==g[-1]
    nm=t.get('name:ko') or t.get('name')
    if 'building' in t and closed and len(g)>=4:
        c=c[:-2]; cx=sum(c[0::2])/(len(c)/2); cz=sum(c[1::2])/(len(c)/2)
        if not(x0<=cx<=x1 and z0<=cz<=z1): continue
        a=area(c); bt=t['building']; h=num(t.get('height'))
        if h is None and t.get('building:levels'):
            lv=num(t['building:levels']); h=lv*3.2+1 if lv else None
        if h is None:
            r=int(hashlib.md5(str(e['id']).encode()).hexdigest()[:4],16)/65535
            if bt=='greenhouse': h=3
            elif bt in('gate','roof'): h=6
            elif a<50: h=3+r*0.8
            elif a<120: h=3.5+r*3
            elif a<300: h=6+r*6
            elif a<800: h=9+r*9
            elif a<2500: h=12+r*12
            else: h=10+r*8
            if bt=='school': h=max(h,10)
            if bt=='apartments': h=max(h,18)
        h=max(2,min(h,200))
        cat={'school':1,'greenhouse':2,'industrial':3,'warehouse':3,'factory':3,'train_station':4}.get(bt,0)
        if t.get('historic') or t.get('tourism') in('attraction','museum','viewpoint') or bt in ('gate','roof','temple','shrine'): cat=5
        rec=[c,round(h,1),cat]
        if nm: rec.append(nm); named.setdefault(nm,('b',len(B),cx,cz))
        B.append(rec)
    elif 'highway' in t and t['highway'] in RW and t.get('area')!='yes':
        R.append([c,RW[t['highway']],1 if t['highway'] in MAJ else 0])
    elif 'waterway' in t and not closed:
        Wt.append([c,{'river':30,'canal':8,'stream':3}.get(t['waterway'],2)])
    else:
        k=t.get('landuse') or t.get('natural') or t.get('leisure')
        if closed and k in LC: L.append([c[:-2],LC[k]])
        if nm and closed: named.setdefault(nm,('a',-1,sum(c[0::2])/(len(c)/2),sum(c[1::2])/(len(c)/2)))
LM=[('남대문','남대문'),('자남산려관','자남산려관'),('개성시인민위원회','개성시인민위원회'),('개성역','개성역'),('개성학생소년궁전','개성학생소년궁전'),
('개성시문화회관','개성시문화회관'),('개성백화점','개성백화점'),('개성영화관','개성영화관'),('표충비','표충 기념물을 위한 파빌리온'),('고려박물관(성균관)','명륜당(明倫堂)'),
('개성혁명역사박물관','개성혁명역사박물관'),('눌리문','눌리문'),('고려 태조 현릉(왕건릉)','고려 태조 현릉'),
('개성공단 지원센터','개성공단 종합지원센터'),('판문각','판문각'),('정전협정 조인장','정전협정 회담 건물'),('자유의 집','자유의 집'),('평화의 집','평화의 집'),
('통일각','통일각'),('대성동 마을','대성동회관'),('캠프 보니파스','캠프 보니파스'),('캠프 그리브스','캠프그리브스 유스호스텔'),('도라산역','도라산역'),
('도라산 평화공원','도라산 평화공원'),('오두산 통일전망대','오두산통일전망대'),('헤이리 예술마을','헤이리 사무국')]
P=[]
for lab,key in LM:
    if key in named:
        k,i,cx,cz=named[key]; P.append([lab,round(cx,1),round(cz,1),i, B[i][1] if i>=0 else 0])
    else: print('missing',key,file=sys.stderr)
t37=tifffile.imread(sys.argv[2]);t38=tifffile.imread(sys.argv[3]);print(t37.shape,t38.shape,file=sys.stderr)
a=np.vstack([t38,t37]) # row0 = 39N
r0,r1=round((39-N)*3600),round((39-S)*3600); c0,c1=round((W-126)*3600),round((E-126)*3600)
st=2; gr=np.maximum(a[r0:r1+1:st,c0:c1+1:st],0)
# Songaksan summit: highest cell in a window around 38.00N 126.54E
w0,w1=round((39-38.025)*3600),round((39-37.99)*3600);v0,v1=round((126.52-126)*3600),round((126.58-126)*3600)
win=a[w0:w1,v0:v1];pi,pj=np.unravel_index(win.argmax(),win.shape);plat=39-(w0+pi)/3600;plon=126+(v0+pj)/3600
# water: flattened low areas (sea = 0 m, rivers flattened at 0.5-2.5 m) at full 1" resolution
g=a[r0:r1+1,c0:c1+1].astype(np.float64)
pw=np.pad(g,2,mode='edge');rng=sw(pw,(5,5)).max(axis=(2,3))-sw(pw,(5,5)).min(axis=(2,3))
m=((rng<0.01)&(g<25))|(g<=0)
dil=lambda x,k:sw(np.pad(x,k),(2*k+1,2*k+1)).max(axis=(2,3))
ero=lambda x,k:sw(np.pad(x,k,constant_values=True),(2*k+1,2*k+1)).min(axis=(2,3))
m=dil(ero(dil(m,2),2),1)
wimg=Image.new('RGBA',(m.shape[1],m.shape[0]),(255,255,255,0));wimg.putalpha(Image.fromarray((m*255).astype(np.uint8),'L'))
wb=io.BytesIO();wimg.save(wb,'PNG',optimize=True)
dem={'nx':gr.shape[1],'nz':gr.shape[0],'x0':round(x0,1),'x1':round(x0+(gr.shape[1]-1)*st/3600*kx,1),'z0':round(z0,1),'z1':round(z0+(gr.shape[0]-1)*st/3600*ky,1),'h':[int(round(v*2)) for v in gr.ravel()],'water':'data:image/png;base64,'+base64.b64encode(wb.getvalue()).decode()}
P.append(['송악산 정상',round(X(plon),1),round(Z(plat),1),-1,0])
print(len(B),len(R),len(L),len(Wt),len(P),dem['nx'],dem['nz'],file=sys.stderr)
os.makedirs(OUT,exist_ok=True)
json.dump({'b':B,'r':R,'l':L,'w':Wt,'p':P},open(os.path.join(OUT,'city.json'),'w'),ensure_ascii=False,separators=(',',':'))
json.dump(dem,open(os.path.join(OUT,'dem.json'),'w'),separators=(',',':'))
