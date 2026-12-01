# -*- coding: utf-8 -*-
"""Coloca móveis simples em ambientes com retângulo confirmado e valida geometria."""
import json
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PL = json.loads((ROOT/'blender/plantas.json').read_text())
PREP = json.loads((ROOT/'qa/plantas_prep.json').read_text())

L, W, TF = 32.75, 17.28, 0.20
YFL = dict(terreo=1.48, pav2=5.16)
WALL = 0.15
DOOR_CLEAR = 1.0
RAIO = 0.30

# Ambientes com retângulo confirmado (paredes internas + fachadas + portas das plantas)
ROOMS = [
    # terreo
    dict(name='CONSULT. INDIF. 01', floor='terreo', x0=17.95, x1=21.35, z0=13.86, z1=17.08, kind='consultorio'),
    dict(name='CONSULT. INDIF. 02', floor='terreo', x0=21.46, x1=24.85, z0=13.86, z1=17.08, kind='consultorio'),
    dict(name='CONSULT. INDIF. 03', floor='terreo', x0=24.96, x1=28.35, z0=13.86, z1=17.08, kind='consultorio'),
    dict(name='CONSULT. UROLOGIA / GINECOLOGIA', floor='terreo', x0=28.47, x1=32.55, z0=13.87, z1=17.08, kind='consultorio'),
    dict(name='TESTE ERGOMÉTRICO', floor='terreo', x0=17.96, x1=20.94, z0=8.11, z1=12.16, kind='exame'),
    dict(name='VESTIÁRIO', floor='terreo', x0=21.05, x1=22.55, z0=8.11, z1=9.98, kind='vestiario'),
    dict(name='ULTRASSONOGRAFIA', floor='terreo', x0=22.65, x1=25.04, z0=8.11, z1=12.10, kind='exame'),
    dict(name='SALA DE PROCEDIMENTOS', floor='terreo', x0=25.17, x1=28.05, z0=8.11, z1=12.10, kind='exame'),
    dict(name='CONSULT. INDIF. 04', floor='terreo', x0=29.75, x1=32.55, z0=7.94, z1=12.10, kind='consultorio'),
    dict(name='SALA DE UTILIDADES', floor='terreo', x0=29.73, x1=32.55, z0=5.76, z1=7.82, kind='utilidades'),
    dict(name='CONSULT. INDIF. 05', floor='terreo', x0=29.75, x1=32.55, z0=3.45, z1=5.62, kind='consultorio'),
    dict(name='T.I.', floor='terreo', x0=23.45, x1=24.45, z0=5.98, z1=8.00, kind='ti'),
    dict(name='I.S. NORTE', floor='terreo', x0=30.96, x1=32.55, z0=12.21, z1=13.70, kind='wc'),
    dict(name='I.S. CENTRO', floor='terreo', x0=21.05, x1=22.54, z0=11.19, z1=12.11, kind='wc'),
    dict(name='I.S.M. FUNC.', floor='terreo', x0=25.76, x1=26.85, z0=6.01, z1=8.00, kind='wc'),
    dict(name='I.S.F. FUNC.', floor='terreo', x0=26.95, x1=28.05, z0=5.99, z1=8.00, kind='wc'),
    dict(name='I.S. P.C.D. PAC.', floor='terreo', x0=22.88, x1=24.45, z0=1.95, z1=5.90, kind='wc'),
    dict(name='I.S.F. PAC.', floor='terreo', x0=25.47, x1=26.34, z0=0.82, z1=4.44, kind='wc'),
    dict(name='I.S.M. PAC.', floor='terreo', x0=27.38, x1=28.35, z0=2.04, z1=4.36, kind='wc'),
    dict(name='INFUSÃO', floor='terreo', x0=28.46, x1=30.70, z0=0.61, z1=3.28, kind='infusao'),
    # pav2
    dict(name='CONSULT. PEDIATRIA 01', floor='pav2', x0=14.55, x1=18.20, z0=6.06, z1=9.80, kind='consultorio'),
    dict(name='CONSULT. PEDIATRIA 02', floor='pav2', x0=18.31, x1=21.70, z0=6.06, z1=9.80, kind='consultorio'),
    dict(name='CONSULT. INDIF. 06', floor='pav2', x0=21.80, x1=25.21, z0=6.10, z1=9.80, kind='consultorio'),
    dict(name='CONSULT. PEDIATRIA 03', floor='pav2', x0=14.55, x1=17.80, z0=0.20, z1=4.04, kind='consultorio'),
    dict(name='I.S. FEM / FRALDÁRIO', floor='pav2', x0=14.55, x1=16.55, z0=4.16, z1=5.95, kind='wc_fraldario'),
    dict(name='I.S. MASC.', floor='pav2', x0=16.55, x1=17.86, z0=4.16, z1=5.95, kind='wc'),
]

SKIPPED = [
    dict(name='CIRCULAÇÃO', floor='terreo', reason='circulação / passagem, sem móvel'),
    dict(name='GR.B. RESÍD.', floor='terreo', reason='depósito de resíduos (1,8 m²), não é ambiente de uso com móvel'),
    dict(name='GR.A/E RESÍD.', floor='terreo', reason='depósito de resíduos (1,83 m²), não é ambiente de uso com móvel'),
    dict(name='DML', floor='terreo', reason='retângulo obtido ficou estreito demais (~0,5 m) para confirmar o vão'),
    dict(name='RECEPÇÃO / ESPERA', floor='terreo', reason='vão aberto com a espera sul; o retângulo exclusivo não fecha (área da planta 32,66 m²)'),
    dict(name='ESPERA SUL', floor='terreo', reason='mesmo vão aberto da recepção; sem parede que separe os dois rótulos'),
    dict(name='ESPERA NORTE', floor='terreo', reason='retângulo vazava para o hall da recepção; área não fecha com os 11 m² da planta'),
    dict(name='ELEVADOR', floor='terreo', reason='núcleo de circulação, sem móvel'),
    dict(name='ESCADA', floor='terreo', reason='núcleo de circulação, sem móvel'),
    dict(name='ESPERA', floor='pav2', reason='vão aberto com o espaço kids; área (27,08 m²) não fecha num retângulo exclusivo'),
    dict(name='ESPAÇO KIDS', floor='pav2', reason='não há parede fechada até a espera; área da planta 3,42 m² não confirma um retângulo próprio'),
    dict(name='TERRAÇO DESCOBERTO', floor='pav2', reason='área descoberta, sem móvel de interior'),
    dict(name='SUBSOLO 1', floor='ss1', reason='garagem / vagas, sem móvel'),
    dict(name='SUBSOLO 2', floor='ss2', reason='garagem / vagas, sem móvel'),
    dict(name='sala do gerador (SS1)', floor='ss1', reason='área técnica, não é mobiliário de ambiente de uso'),
]

EXTRA_DOORS = {
    'terreo': [
        dict(x0=14.35, x1=14.35+TF, z0=3.96, z1=5.21),
        dict(x0=17.75, x1=17.75+TF, z0=12.33, z1=13.59),
    ],
    'pav2': [
        dict(x0=25.41-TF, x1=25.41, z0=4.74, z1=5.80),
    ],
}

def all_doors(fl):
    doors = [dict(x0=d['x0'], x1=d['x1'], z0=d['z0'], z1=d['z1']) for d in PL[fl]['doors']]
    doors += list(EXTRA_DOORS.get(fl, []))
    for d in PREP[fl]['doors']:
        if not any(abs(e['x0']-d['x0'])<0.05 and abs(e['z0']-d['z0'])<0.05 for e in doors):
            doors.append(dict(x0=d['x0'], x1=d['x1'], z0=d['z0'], z1=d['z1']))
    return doors

def overlap(a, b):
    return not (a[2] <= b[0] + 1e-6 or a[0] >= b[2] - 1e-6 or a[3] <= b[1] + 1e-6 or a[1] >= b[3] - 1e-6)

def doors_of(room, doors, tol=0.30):
    x0,x1,z0,z1 = room['x0'],room['x1'],room['z0'],room['z1']
    out = []
    for d in doors:
        if d['x1'] < x0-tol or d['x0'] > x1+tol or d['z1'] < z0-tol or d['z0'] > z1+tol:
            continue
        # must actually touch a side
        cx, cz = (d['x0']+d['x1'])/2, (d['z0']+d['z1'])/2
        vert = (d['z1']-d['z0']) >= (d['x1']-d['x0'])
        if vert and (abs(cx-x0) <= tol or abs(cx-x1) <= tol) and d['z1'] > z0-0.05 and d['z0'] < z1+0.05:
            out.append(d)
        elif (not vert) and (abs(cz-z0) <= tol or abs(cz-z1) <= tol) and d['x1'] > x0-0.05 and d['x0'] < x1+0.05:
            out.append(d)
    return out

def door_zones(room, doors):
    x0,x1,z0,z1 = room['x0'],room['x1'],room['z0'],room['z1']
    zones = []
    sides = []
    for d in doors:
        vert = (d['z1']-d['z0']) >= (d['x1']-d['x0'])
        if vert:
            cx = (d['x0']+d['x1'])/2
            za, zb = min(d['z0'], d['z1'])-0.08, max(d['z0'], d['z1'])+0.08
            if abs(cx-x0) <= abs(cx-x1):
                zones.append((x0, x0+DOOR_CLEAR, za, zb)); sides.append('w')
            else:
                zones.append((x1-DOOR_CLEAR, x1, za, zb)); sides.append('e')
        else:
            cz = (d['z0']+d['z1'])/2
            xa, xb = min(d['x0'], d['x1'])-0.08, max(d['x0'], d['x1'])+0.08
            if abs(cz-z0) <= abs(cz-z1):
                zones.append((xa, xb, z0, z0+DOOR_CLEAR)); sides.append('s')
            else:
                zones.append((xa, xb, z1-DOOR_CLEAR, z1)); sides.append('n')
    return zones, sides

def box_ok(b, room, zones, existing, margin=WALL):
    x0,z0,x1,z1 = b
    if x0 < room['x0']+margin-1e-6 or x1 > room['x1']-margin+1e-6: return False
    if z0 < room['z0']+margin-1e-6 or z1 > room['z1']-margin+1e-6: return False
    if x1-x0 < 0.08 or z1-z0 < 0.08: return False
    for z in zones:
        if overlap(b, z): return False
    for e in existing:
        if overlap(b, e['xz']): return False
    return True

def try_place(cx, cz, sx, sz, room, zones, existing, margin=WALL):
    b = (cx-sx/2, cz-sz/2, cx+sx/2, cz+sz/2)
    if box_ok(b, room, zones, existing, margin):
        return b
    return None

def against_wall(room, sx, sz, wall, zones, existing, margin=WALL):
    """Place a sx×sz box against a wall, centered, then slide if needed."""
    x0,x1,z0,z1 = room['x0'],room['x1'],room['z0'],room['z1']
    mid_x, mid_z = (x0+x1)/2, (z0+z1)/2
    if wall == 'n':
        cz = z1 - margin - sz/2
        xs = [mid_x] + [mid_x + o for o in (0.4, -0.4, 0.8, -0.8, 1.2, -1.2, 1.6, -1.6)]
        for cx in xs:
            b = try_place(cx, cz, sx, sz, room, zones, existing, margin)
            if b: return b
    if wall == 's':
        cz = z0 + margin + sz/2
        xs = [mid_x] + [mid_x + o for o in (0.4, -0.4, 0.8, -0.8, 1.2, -1.2, 1.6, -1.6)]
        for cx in xs:
            b = try_place(cx, cz, sx, sz, room, zones, existing, margin)
            if b: return b
    if wall == 'w':
        cx = x0 + margin + sx/2
        zs = [mid_z] + [mid_z + o for o in (0.4, -0.4, 0.8, -0.8, 1.2, -1.2, 1.6, -1.6)]
        for cz in zs:
            b = try_place(cx, cz, sx, sz, room, zones, existing, margin)
            if b: return b
    if wall == 'e':
        cx = x1 - margin - sx/2
        zs = [mid_z] + [mid_z + o for o in (0.4, -0.4, 0.8, -0.8, 1.2, -1.2, 1.6, -1.6)]
        for cz in zs:
            b = try_place(cx, cz, sx, sz, room, zones, existing, margin)
            if b: return b
    return None

def first_wall(room, sx, sz, order, zones, existing, margin=WALL):
    for w in order:
        b = against_wall(room, sx, sz, w, zones, existing, margin)
        if b: return b, w
    return None, None

def opposite(sides):
    opp = {'n':'s','s':'n','e':'w','w':'e'}
    order = []
    for s in sides:
        if opp[s] not in order: order.append(opp[s])
    for s in 'nsew':
        if s not in order: order.append(s)
    return order or list('nsew')

def add(pieces, room, kind, xz, y0, sy, color, rot=0):
    x0,z0,x1,z1 = xz
    pieces.append(dict(
        room=room['name'], floor=room['floor'], kind=kind,
        x=round((x0+x1)/2, 3), z=round((z0+z1)/2, 3),
        sx=round(x1-x0, 3), sz=round(z1-z0, 3),
        y0=round(y0, 3), sy=round(sy, 3),
        color=color, xz=[round(v,3) for v in xz],
    ))

# colors
WOOD, WOOD2 = '#6b5344', '#8a6e4b'
CHAIR, CHAIR2 = '#4a5560', '#3a434c'
COUCH = '#cfc6b8'
WHITE = '#e8e6e1'
CAB = '#5c6168'
METAL = '#4a5560'
SOFA = '#5a6a70'

def layout(room, doors):
    zones, sides = door_zones(room, doors_of(room, doors))
    pieces = []; existing = []
    kind = room['kind']
    order = opposite(sides)

    def put(kind, sx, sz, y0, sy, color, walls=None, margin=WALL):
        b, w = first_wall(room, sx, sz, walls or order, zones, existing, margin)
        if not b:
            return None
        rec = dict(xz=b)
        existing.append(rec)
        add(pieces, room, kind, b, y0, sy, color)
        return b, w

    if kind == 'consultorio':
        desk = put('mesa', 1.40, 0.65, 0.0, 0.75, WOOD)
        if not desk:
            return [], 'não coube a mesa com folga das paredes e 1 m na frente da porta'
        # chair (doctor) in front of desk, inward
        bx, wall = desk
        cx, cz = (bx[0]+bx[2])/2, (bx[1]+bx[3])/2
        off = 0.55
        if wall == 'n': cz = bz = cz - off
        elif wall == 's': cz = cz + off
        elif wall == 'w': cx = cx + off
        elif wall == 'e': cx = cx - off
        ch = try_place(cx, cz, 0.48, 0.48, room, zones, existing)
        if ch:
            existing.append(dict(xz=ch)); add(pieces, room, 'cadeira', ch, 0.0, 0.46, CHAIR)
        # visitor chair to the side, further inward
        vx, vz = (room['x0']+room['x1'])/2, (room['z0']+room['z1'])/2
        # nudge toward room center from door
        vis = try_place(vx, vz, 0.48, 0.48, room, zones, existing)
        if not vis:
            for dx,dz in ((0.5,0),( -0.5,0),(0,0.5),(0,-0.5),(0.7,0.4),(-0.7,0.4)):
                vis = try_place(vx+dx, vz+dz, 0.48, 0.48, room, zones, existing)
                if vis: break
        if vis:
            existing.append(dict(xz=vis)); add(pieces, room, 'cadeira', vis, 0.0, 0.46, CHAIR2)
        return pieces, None

    if kind == 'exame':
        couch = put('maca', 1.80, 0.70, 0.0, 0.55, COUCH, margin=0.18)
        if not couch:
            couch = put('maca', 1.60, 0.65, 0.0, 0.55, COUCH, margin=0.15)
        if not couch:
            return [], 'não coube a maca com folga e passagem da porta'
        put('armario', 0.70, 0.40, 0.0, 1.10, CAB)
        return pieces, None

    if kind == 'vestiario':
        if not put('banco', 1.10, 0.38, 0.0, 0.45, WOOD):
            if not put('banco', 0.80, 0.36, 0.0, 0.45, WOOD):
                return [], 'não coube o banco'
        put('armario', 0.45, 0.40, 0.0, 1.60, METAL)
        return pieces, None

    if kind == 'utilidades':
        if not put('bancada', 1.20, 0.50, 0.0, 0.90, CAB):
            if not put('bancada', 0.90, 0.45, 0.0, 0.90, CAB):
                return [], 'não coube a bancada'
        return pieces, None

    if kind == 'ti':
        if not put('mesa', 0.70, 0.48, 0.0, 0.75, WOOD, margin=0.10):
            if not put('mesa', 0.60, 0.42, 0.0, 0.75, WOOD, margin=0.08):
                return [], 'não coube a mesa no T.I. (vão estreito)'
        put('rack', 0.36, 0.36, 0.0, 1.20, METAL, margin=0.08)
        return pieces, None

    if kind in ('wc', 'wc_fraldario'):
        # toilet against back wall, sink on a side
        toilet = put('vaso', 0.38, 0.62, 0.0, 0.42, WHITE, margin=0.12)
        if not toilet:
            toilet = put('vaso', 0.36, 0.55, 0.0, 0.42, WHITE, margin=0.10)
        if not toilet:
            return [], 'não coube o vaso com 1 m livre na frente da porta'
        sink = put('lavatorio', 0.48, 0.38, 0.75, 0.18, WHITE, margin=0.10)
        if kind == 'wc_fraldario':
            put('trocador', 0.80, 0.45, 0.0, 0.90, WOOD2, margin=0.12)
        if not sink and not pieces:
            return [], 'não coube louça no I.S.'
        return pieces, None

    if kind == 'infusao':
        a = put('poltrona', 0.70, 1.50, 0.0, 0.55, SOFA)
        if not a:
            return [], 'não coube a poltrona de infusão'
        put('poltrona', 0.70, 1.50, 0.0, 0.55, SOFA)
        put('mesinha', 0.40, 0.40, 0.0, 0.50, WOOD2)
        return pieces, None

    return [], 'tipo desconhecido'

def validate(pieces, room, doors):
    zones, _ = door_zones(room, doors_of(room, doors))
    errs = []
    for p in pieces:
        xz = tuple(p['xz'])
        if not box_ok(xz, room, [], [], margin=WALL-0.001):
            # wc may use margin 0.10
            if not box_ok(xz, room, [], [], margin=0.099):
                errs.append(f"{p['kind']} fora do retângulo ou sem folga de parede")
        for z in zones:
            if overlap(xz, z):
                errs.append(f"{p['kind']} invade a faixa de 1,0 m da porta")
    # pieces vs each other
    for i,a in enumerate(pieces):
        for b in pieces[i+1:]:
            if overlap(tuple(a['xz']), tuple(b['xz'])):
                errs.append(f"{a['kind']} sobrepõe {b['kind']}")
    return errs

def main():
    furnished, failed = [], []
    all_pieces = []
    doors_by = {fl: all_doors(fl) for fl in ('terreo','pav2')}
    for room in ROOMS:
        doors = doors_by[room['floor']]
        pieces, why = layout(room, doors)
        errs = validate(pieces, room, doors) if pieces else []
        if not pieces or errs:
            failed.append(dict(name=room['name'], floor=room['floor'], kind=room['kind'],
                               reason=why or '; '.join(errs), rect=[room['x0'],room['x1'],room['z0'],room['z1']]))
            continue
        furnished.append(dict(name=room['name'], floor=room['floor'], kind=room['kind'],
                              rect=[room['x0'],room['x1'],room['z0'],room['z1']],
                              area=round((room['x1']-room['x0'])*(room['z1']-room['z0']), 2),
                              moveis=[p['kind'] for p in pieces], n=len(pieces)))
        all_pieces.extend(pieces)
        print(f"OK  {room['floor']:6s} {room['name']:36s}  {', '.join(p['kind'] for p in pieces)}")
    for f in failed:
        print(f"NO  {f['floor']:6s} {f['name']:36s}  {f['reason']}")

    # maps
    for fl, bounds, sc in (('terreo',(14.2,33.0,-0.2,17.5),30), ('pav2',(14.2,25.6,-0.2,10.2),42)):
        x0,x1,z0,z1=bounds
        img=Image.new('RGB',(int((x1-x0)*sc)+8,int((z1-z0)*sc)+8),(248,246,240))
        dr=ImageDraw.Draw(img)
        def xy(x,z):
            return (int((x-x0)*sc)+4, int((z1-z)*sc)+4)
        for w in PL[fl]['walls']:
            try: dr.polygon([xy(*p) for p in w['o']], fill=(70,70,70), outline=(30,30,30))
            except: pass
        for r in [r for r in ROOMS if r['floor']==fl]:
            dr.rectangle([xy(r['x0'],r['z1']), xy(r['x1'],r['z0'])], outline=(30,90,160), width=2)
            # door zones
            zs,_=door_zones(r, doors_of(r, doors_by[fl]))
            for z in zs:
                p1,p2=xy(z[0],z[3]), xy(z[2],z[1])
                a=(min(p1[0],p2[0]), min(p1[1],p2[1])); b=(max(p1[0],p2[0]), max(p1[1],p2[1]))
                if b[0]>a[0] and b[1]>a[1]:
                    dr.rectangle([a,b], outline=(200,40,40), width=1)
        for p in all_pieces:
            if p['floor']!=fl: continue
            a=p['xz']
            col={'mesa':(120,90,60),'cadeira':(70,80,90),'maca':(200,190,170),'armario':(90,95,100),
                 'banco':(120,90,60),'rack':(70,70,75),'vaso':(230,230,225),'lavatorio':(230,230,225),
                 'poltrona':(90,100,110),'mesinha':(130,110,80),'bancada':(90,95,100),'trocador':(140,120,90)}.get(p['kind'],(80,80,80))
            dr.rectangle([xy(a[0],a[3]), xy(a[2],a[1])], fill=col, outline=(20,20,20))
        out = ROOT/'prints/passeio'/f'mapa-moveis-{fl}.png'
        img.save(out)
        print('wrote', out)

    data = dict(rooms=furnished, failed=failed, skipped=SKIPPED, pieces=all_pieces,
                wall_margin=WALL, door_clear=DOOR_CLEAR)
    (HERE/'moveis.json').write_text(json.dumps(data, ensure_ascii=False, indent=2))
    print(f"\n{len(furnished)} ambientes com móvel, {len(failed)} falharam o encaixe, {len(all_pieces)} peças")

if __name__ == '__main__':
    main()
