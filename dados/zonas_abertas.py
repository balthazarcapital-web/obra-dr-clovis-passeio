# -*- coding: utf-8 -*-
"""Tenta marcar retângulos seguros na recepção/esperas a partir das paredes das plantas."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PL = json.loads((ROOT/'blender/plantas.json').read_text())
PREP = json.loads((ROOT/'qa/plantas_prep.json').read_text())

# ambientes já confirmados (não podem ser ocupados pela espera)
CONFIRMED = [
    dict(name='CONSULT. INDIF. 01', floor='terreo', x0=17.95, x1=21.35, z0=13.86, z1=17.08),
    dict(name='CONSULT. INDIF. 02', floor='terreo', x0=21.46, x1=24.85, z0=13.86, z1=17.08),
    dict(name='CONSULT. INDIF. 03', floor='terreo', x0=24.96, x1=28.35, z0=13.86, z1=17.08),
    dict(name='CONSULT. UROLOGIA / GINECOLOGIA', floor='terreo', x0=28.47, x1=32.55, z0=13.87, z1=17.08),
    dict(name='TESTE ERGOMÉTRICO', floor='terreo', x0=17.96, x1=20.94, z0=8.11, z1=12.16),
    dict(name='VESTIÁRIO', floor='terreo', x0=21.05, x1=22.55, z0=8.11, z1=9.98),
    dict(name='ULTRASSONOGRAFIA', floor='terreo', x0=22.65, x1=25.04, z0=8.11, z1=12.10),
    dict(name='SALA DE PROCEDIMENTOS', floor='terreo', x0=25.17, x1=28.05, z0=8.11, z1=12.10),
    dict(name='CONSULT. INDIF. 04', floor='terreo', x0=29.75, x1=32.55, z0=7.94, z1=12.10),
    dict(name='SALA DE UTILIDADES', floor='terreo', x0=29.73, x1=32.55, z0=5.76, z1=7.82),
    dict(name='CONSULT. INDIF. 05', floor='terreo', x0=29.75, x1=32.55, z0=3.45, z1=5.62),
    dict(name='T.I.', floor='terreo', x0=23.45, x1=24.45, z0=5.98, z1=8.00),
    dict(name='I.S. NORTE', floor='terreo', x0=30.96, x1=32.55, z0=12.21, z1=13.70),
    dict(name='I.S. CENTRO', floor='terreo', x0=21.05, x1=22.54, z0=11.19, z1=12.11),
    dict(name='I.S.M. FUNC.', floor='terreo', x0=25.76, x1=26.85, z0=6.01, z1=8.00),
    dict(name='I.S.F. FUNC.', floor='terreo', x0=26.95, x1=28.05, z0=5.99, z1=8.00),
    dict(name='I.S. P.C.D. PAC.', floor='terreo', x0=22.88, x1=24.45, z0=1.95, z1=5.90),
    dict(name='I.S.F. PAC.', floor='terreo', x0=25.47, x1=26.34, z0=0.82, z1=4.44),
    dict(name='I.S.M. PAC.', floor='terreo', x0=27.38, x1=28.35, z0=2.04, z1=4.36),
    dict(name='INFUSÃO', floor='terreo', x0=28.46, x1=30.70, z0=0.61, z1=3.28),
    dict(name='CONSULT. PEDIATRIA 01', floor='pav2', x0=14.55, x1=18.20, z0=6.06, z1=9.80),
    dict(name='CONSULT. PEDIATRIA 02', floor='pav2', x0=18.31, x1=21.70, z0=6.06, z1=9.80),
    dict(name='CONSULT. INDIF. 06', floor='pav2', x0=21.80, x1=25.21, z0=6.10, z1=9.80),
    dict(name='CONSULT. PEDIATRIA 03', floor='pav2', x0=14.55, x1=17.80, z0=0.20, z1=4.04),
    dict(name='I.S. FEM / FRALDÁRIO', floor='pav2', x0=14.55, x1=16.55, z0=4.16, z1=5.95),
    dict(name='I.S. MASC.', floor='pav2', x0=16.55, x1=17.86, z0=4.16, z1=5.95),
]

LABELS = [
    dict(name='RECEPÇÃO / ESPERA', floor='terreo', x=16.0, z=5.6, expected=32.66, kind='recepcao'),
    dict(name='ESPERA SUL', floor='terreo', x=16.0, z=2.6, expected=13.16, kind='espera'),
    dict(name='ESPERA NORTE', floor='terreo', x=19.9, z=6.6, expected=11.00, kind='espera'),
    dict(name='ESPERA', floor='pav2', x=22.8, z=5.0, expected=27.08, kind='espera'),
    dict(name='ESPAÇO KIDS', floor='pav2', x=23.6, z=1.6, expected=3.42, kind='kids'),
]

# porta de entrada (fachada oeste, térreo)
EXTRA_DOORS = {
    'terreo': [dict(x0=14.35, x1=14.55, z0=3.96, z1=5.21),
               dict(x0=17.75, x1=17.95, z0=12.33, z1=13.59)],
    'pav2': [dict(x0=25.21, x1=25.41, z0=4.74, z1=5.80)],
}

RES = 0.04  # 4 cm

def doors_all(fl):
    doors = [dict(x0=d['x0'], x1=d['x1'], z0=d['z0'], z1=d['z1']) for d in PL[fl]['doors']]
    doors += EXTRA_DOORS.get(fl, [])
    for d in PREP[fl]['doors']:
        if not any(abs(e['x0']-d['x0'])<0.05 and abs(e['z0']-d['z0'])<0.05 for e in doors):
            doors.append(dict(x0=d['x0'], x1=d['x1'], z0=d['z0'], z1=d['z1']))
    return doors

def bounds_of(fl):
    xs, zs = [], []
    for w in PL[fl]['walls']:
        for p in w['o']:
            xs.append(p[0]); zs.append(p[1])
    return min(xs)-0.5, max(xs)+0.5, min(zs)-0.5, max(zs)+0.5

def rasterize(fl):
    xmin,xmax,zmin,zmax = bounds_of(fl)
    W = int((xmax-xmin)/RES)+1
    H = int((zmax-zmin)/RES)+1
    # 0 empty, 1 wall, 2 confirmed room (blocked for new zones), 3 door
    grid = bytearray(W*H)

    def ix(x,z):
        return int((x-xmin)/RES), int((z-zmin)/RES)

    def setcell(i,j,v):
        if 0<=i<W and 0<=j<H:
            grid[j*W+i] = v

    def paint_poly(poly, v):
        # crude: fill polygon AABB then point-in? Better: raster edges thick and scan fill of convex
        # walls are thin quads. Paint all edge segments thick.
        pts = poly
        for a,b in zip(pts, pts[1:]+[pts[0]]):
            steps = max(2, int(max(abs(b[0]-a[0]), abs(b[1]-a[1]))/RES)+2)
            for t in range(steps+1):
                x = a[0] + (b[0]-a[0])*t/steps
                z = a[1] + (b[1]-a[1])*t/steps
                i,j = ix(x,z)
                for di in range(-1,2):
                    for dj in range(-1,2):
                        setcell(i+di,j+dj,v)

    def fill_rect(x0,x1,z0,z1,v):
        i0,j0 = ix(x0,z0); i1,j1 = ix(x1,z1)
        for j in range(min(j0,j1), max(j0,j1)+1):
            for i in range(min(i0,i1), max(i0,i1)+1):
                setcell(i,j,v)

    for w in PL[fl]['walls']:
        paint_poly(w['o'], 1)
    # also prep walls if any
    if 'walls' in PREP[fl]:
        for w in PREP[fl]['walls']:
            if 'o' in w:
                paint_poly(w['o'], 1)
    for r in CONFIRMED:
        if r['floor']!=fl: continue
        fill_rect(r['x0'], r['x1'], r['z0'], r['z1'], 2)
    for d in doors_all(fl):
        fill_rect(d['x0'], d['x1'], d['z0'], d['z1'], 3)
    return grid, W, H, xmin, zmin

def flood(grid,W,H, i,j):
    if not (0<=i<W and 0<=j<H): return set()
    if grid[j*W+i] in (1,2): return set()
    seen=set(); stack=[(i,j)]
    while stack:
        x,y=stack.pop()
        if not (0<=x<W and 0<=y<H): continue
        k=y*W+x
        if k in seen: continue
        if grid[k]==1: continue  # walls stop; confirmed rooms also stop? we allow walking around them
        if grid[k]==2: continue
        seen.add(k)
        stack.extend(((x+1,y),(x-1,y),(x,y+1),(x,y-1)))
    return seen

def largest_rect_in(seen, W, H, i0, j0, max_cells_x, max_cells_z):
    """Largest AABB inside `seen` that contains (i0,j0), optionally capped, 4-dir grow."""
    # grow greedily from seed
    x0=x1=i0; y0=y1=j0
    if (j0*W+i0) not in seen:
        return None
    def ok(a,b,c,d):
        for y in range(c,d+1):
            for x in range(a,b+1):
                if (y*W+x) not in seen:
                    return False
        return True
    changed=True
    while changed:
        changed=False
        # try expand each side
        if ok(x0-1,x1,y0,y1) and (x1-(x0-1)+1)<=max_cells_x:
            x0-=1; changed=True
        if ok(x0,x1+1,y0,y1) and (x1+1-x0+1)<=max_cells_x:
            x1+=1; changed=True
        if ok(x0,x1,y0-1,y1) and (y1-(y0-1)+1)<=max_cells_z:
            y0-=1; changed=True
        if ok(x0,x1,y0,y1+1) and (y1+1-y0+1)<=max_cells_z:
            y1+=1; changed=True
    return x0,x1,y0,y1

def inset_rect(x0,x1,z0,z1, m):
    if x1-x0 < 2*m+0.4 or z1-z0 < 2*m+0.4:
        m2 = min(m, max(0.05, min((x1-x0-0.4)/2, (z1-z0-0.4)/2)))
        return x0+m2, x1-m2, z0+m2, z1-m2
    return x0+m, x1-m, z0+m, z1-m

def main():
    results=[]
    for fl in ('terreo','pav2'):
        grid,W,H,xmin,zmin = rasterize(fl)
        # preview
        img = Image.new('RGB',(W,H),(245,245,242))
        px = img.load()
        cols={1:(50,50,50),2:(180,200,220),3:(200,60,60)}
        for j in range(H):
            for i in range(W):
                v=grid[j*W+i]
                if v in cols: px[i, H-1-j]=cols[v]
        for lab in LABELS:
            if lab['floor']!=fl: continue
            i=int((lab['x']-xmin)/RES); j=int((lab['z']-zmin)/RES)
            seen=flood(grid,W,H,i,j)
            area_flood=len(seen)*(RES**2)
            # cap grow so one label doesn't swallow the whole hall:
            # recepção/espera sul share a hall — limit each to a local cluster
            if lab['kind']=='recepcao':
                mx,mz = int(6.5/RES), int(4.5/RES)
            elif lab['name']=='ESPERA SUL':
                mx,mz = int(6.5/RES), int(3.8/RES)
            elif lab['name']=='ESPERA NORTE':
                mx,mz = int(5.5/RES), int(4.0/RES)
            elif lab['kind']=='kids':
                mx,mz = int(2.6/RES), int(2.2/RES)
            else:
                mx,mz = int(8.0/RES), int(5.5/RES)
            rec=largest_rect_in(seen,W,H,i,j,mx,mz)
            rec_m=None
            if rec:
                x0=xmin+rec[0]*RES; x1=xmin+(rec[1]+1)*RES
                z0=zmin+rec[2]*RES; z1=zmin+(rec[3]+1)*RES
                # inset from walls
                x0,x1,z0,z1 = inset_rect(x0,x1,z0,z1, 0.20)
                rec_m=(round(x0,3),round(x1,3),round(z0,3),round(z1,3))
                area=(x1-x0)*(z1-z0)
                # draw
                def X(x,z):
                    return int((x-xmin)/RES), H-1-int((z-zmin)/RES)
                dr=ImageDraw.Draw(img)
                a,b=X(x0,z1),X(x1,z0)
                dr.rectangle([a,b], outline=(30,140,70), width=2)
                dr.ellipse([i-2,H-1-j-2,i+2,H-1-j+2], fill=(20,90,40))
                print(f"{lab['name']} ({fl}): flood={area_flood:.1f} m²  rect={x1-x0:.2f}x{z1-z0:.2f} = {area:.1f} m²  esperado={lab['expected']}  box={rec_m}")
                results.append(dict(name=lab['name'], floor=fl, kind=lab['kind'], expected=lab['expected'],
                                    flood_m2=round(area_flood,2),
                                    x0=rec_m[0], x1=rec_m[1], z0=rec_m[2], z1=rec_m[3],
                                    w=round(x1-x0,3), d=round(z1-z0,3), area=round(area,2),
                                    ok=area>=2.0))
            else:
                print(f"{lab['name']} ({fl}): FALHOU flood/rect  flood={area_flood:.1f}")
                results.append(dict(name=lab['name'], floor=fl, kind=lab['kind'], expected=lab['expected'],
                                    flood_m2=round(area_flood,2), ok=False, reason='rotulo nao cai em vao livre ou flood vazio'))
        out=ROOT/'prints/passeio'/f'zonas-abertas-{fl}.png'
        out.parent.mkdir(parents=True, exist_ok=True)
        # scale up for readability
        img2=img.resize((W*2,H*2), Image.Resampling.NEAREST)
        img2.save(out)
        print('wrote', out)
    (HERE/'zonas-abertas.json').write_text(json.dumps(results, ensure_ascii=False, indent=2))
    print('done')

if __name__=='__main__':
    main()
