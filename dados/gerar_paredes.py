# -*- coding: utf-8 -*-
"""Painéis de pintura (2 mm) por ambiente, com recorte das portas. Não altera o GLB."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PL = json.loads((ROOT/'blender/plantas.json').read_text())
PREP = json.loads((ROOT/'qa/plantas_prep.json').read_text())
MOVE = json.loads((HERE/'moveis.json').read_text())

YFL = dict(terreo=1.48, pav2=5.16)
# alturas das alvenarias no build_obra.py
H = dict(terreo=3.33, pav2=2.82)
DOOR_H = 2.10
GAP = 0.004          # folga para a pintura ficar dentro do ambiente
THICK = 0.002
EXTRA_DOORS = {
    'terreo': [
        dict(x0=14.35, x1=14.55, z0=3.96, z1=5.21),
        dict(x0=17.75, x1=17.95, z0=12.33, z1=13.59),
    ],
    'pav2': [
        dict(x0=25.21, x1=25.41, z0=4.74, z1=5.80),
    ],
}

# tons claros de clínica (sRGB)
COR = {
    'consultorio_a': '#d5ebe6',   # verde-água suave
    'consultorio_b': '#d4e4ef',   # azul claro
    'exame':         '#d6e5f0',
    'espera':        '#eadfce',   # areia
    'espera_faixa':  '#eadfce',
    'kids':          '#e8dcc8',
    'recepcao':      '#e7efe9',   # off-white com leve verde
    'destaque':      '#4e8a86',   # verde-água / petróleo suave (só 1 parede)
    'wc':            '#d7e6f2',
    'wc_fraldario':  '#d7e6f2',
    'infusao':       '#d9ebe4',
    'vestiario':     '#e6dfd2',
    'utilidades':    '#e6e0d4',
    'ti':            '#e4e8e6',
}

def all_doors(fl):
    doors = [dict(x0=d['x0'], x1=d['x1'], z0=d['z0'], z1=d['z1']) for d in PL[fl]['doors']]
    doors += list(EXTRA_DOORS.get(fl, []))
    for d in PREP[fl]['doors']:
        if not any(abs(e['x0']-d['x0'])<0.05 and abs(e['z0']-d['z0'])<0.05 for e in doors):
            doors.append(dict(x0=d['x0'], x1=d['x1'], z0=d['z0'], z1=d['z1']))
    return doors

def _aabb_overlap(a, b, minlen=0.02):
    ox = min(a[2], b[2]) - max(a[0], b[0])
    oz = min(a[3], b[3]) - max(a[1], b[1])
    return ox >= minlen and oz >= minlen

def doors_of(room, doors, rooms, tol=0.15):
    x0,x1,z0,z1 = room['x0'],room['x1'],room['z0'],room['z1']
    rb = (x0,z0,x1,z1)
    out = []
    for d in doors:
        if d['x1'] < x0-tol or d['x0'] > x1+tol or d['z1'] < z0-tol or d['z0'] > z1+tol:
            continue
        db = (d['x0']-0.05, d['z0']-0.05, d['x1']+0.05, d['z1']+0.05)
        neighbors = sum(1 for o in rooms if o['floor']==room['floor'] and _aabb_overlap(db, (o['x0'],o['z0'],o['x1'],o['z1'])))
        # porta só no vizinho (não neste cômodo)
        if neighbors and not _aabb_overlap((d['x0'],d['z0'],d['x1'],d['z1']), rb, 0.02) and neighbors>=1:
            # se o retângulo da porta não toca este cômodo, ignora
            if not _aabb_overlap((d['x0'],d['z0'],d['x1'],d['z1']), (x0-tol,z0-tol,x1+tol,z1+tol), 0.02):
                continue
        cx, cz = (d['x0']+d['x1'])/2, (d['z0']+d['z1'])/2
        vert = (d['z1']-d['z0']) >= (d['x1']-d['x0'])
        if vert and (abs(cx-x0) <= tol or abs(cx-x1) <= tol) and d['z1'] > z0-0.05 and d['z0'] < z1+0.05:
            out.append(d)
        elif (not vert) and (abs(cz-z0) <= tol or abs(cz-z1) <= tol) and d['x1'] > x0-0.05 and d['x0'] < x1+0.05:
            out.append(d)
    return out

def door_side(room, d, tol=0.15):
    x0,x1,z0,z1 = room['x0'],room['x1'],room['z0'],room['z1']
    cx, cz = (d['x0']+d['x1'])/2, (d['z0']+d['z1'])/2
    vert = (d['z1']-d['z0']) >= (d['x1']-d['x0'])
    if vert:
        return 'w' if abs(cx-x0) <= abs(cx-x1) else 'e'
    return 's' if abs(cz-z0) <= abs(cz-z1) else 'n'

def openings_on(room, doors, side):
    """Intervalos (a,b) na direção da parede, com pequena folga."""
    out = []
    for d in doors:
        if door_side(room, d) != side:
            continue
        if side in 'ns':
            a, b = d['x0']-0.04, d['x1']+0.04
        else:
            a, b = d['z0']-0.04, d['z1']+0.04
        out.append((min(a,b), max(a,b)))
    return out

def subtract(lo, hi, holes):
    """Segmentos [lo,hi] menos furos."""
    segs = [(lo, hi)]
    for a,b in sorted(holes):
        nxt = []
        for s0,s1 in segs:
            if b <= s0 or a >= s1:
                nxt.append((s0,s1)); continue
            if a > s0 + 0.08:
                nxt.append((s0, min(a,s1)))
            if b < s1 - 0.08:
                nxt.append((max(b,s0), s1))
        segs = nxt
    return [(a,b) for a,b in segs if b-a >= 0.10]

def color_for(room, side):
    kind = room['kind']
    name = room['name']
    if kind == 'recepcao' and side == 'n':
        return COR['destaque']  # parede do fundo, de frente para quem entra
    if kind == 'consultorio':
        # alterna verde-água e azul claro
        key = 'consultorio_a' if (hash(name) % 2 == 0) else 'consultorio_b'
        return COR[key]
    return COR.get(kind, '#e8e6e0')

def add_panel(panels, room, x, z, sx, sz, y0, sy, color, side, feature=False):
    if sx < 0.08 or sz < 0.001 or sy < 0.08:
        return
    panels.append(dict(
        room=room['name'], floor=room['floor'], side=side, feature=feature,
        x=round(x,4), z=round(z,4), sx=round(sx,4), sz=round(sz,4),
        y0=round(y0,3), sy=round(sy,3), color=color,
    ))

def walls_for(room, doors):
    x0,x1,z0,z1 = room['x0']+GAP, room['x1']-GAP, room['z0']+GAP, room['z1']-GAP
    if x1-x0 < 0.4 or z1-z0 < 0.4:
        return []
    Hroom = H[room['floor']]
    # deixa 2 cm abaixo da laje para não brigar com o teto
    Hbody = max(1.5, Hroom - 0.02)
    panels = []
    # side: (axis along, wall coord, thickness direction)
    specs = {
        's': dict(lo=x0, hi=x1, mid=lambda a,b: ((a+b)/2, z0 + THICK/2), sx=lambda a,b: b-a, sz=THICK),
        'n': dict(lo=x0, hi=x1, mid=lambda a,b: ((a+b)/2, z1 - THICK/2), sx=lambda a,b: b-a, sz=THICK),
        'w': dict(lo=z0, hi=z1, mid=lambda a,b: (x0 + THICK/2, (a+b)/2), sx=THICK, sz=lambda a,b: b-a),
        'e': dict(lo=z0, hi=z1, mid=lambda a,b: (x1 - THICK/2, (a+b)/2), sx=THICK, sz=lambda a,b: b-a),
    }
    for side, sp in specs.items():
        col = color_for(room, side)
        feat = (room['kind']=='recepcao' and side=='n')
        holes = openings_on(room, doors, side)
        # faixa do peitoril (0 → 2,10): recorta portas
        for a,b in subtract(sp['lo'], sp['hi'], holes):
            sx = sp['sx'](a,b) if callable(sp['sx']) else sp['sx']
            sz = sp['sz'](a,b) if callable(sp['sz']) else sp['sz']
            cx, cz = sp['mid'](a,b)
            add_panel(panels, room, cx, cz, sx, sz, 0.0, min(DOOR_H, Hbody), col, side, feat)
        # verga (2,10 → teto): faixa contínua
        if Hbody > DOOR_H + 0.08:
            a,b = sp['lo'], sp['hi']
            sx = sp['sx'](a,b) if callable(sp['sx']) else sp['sx']
            sz = sp['sz'](a,b) if callable(sp['sz']) else sp['sz']
            cx, cz = sp['mid'](a,b)
            add_panel(panels, room, cx, cz, sx, sz, DOOR_H, Hbody-DOOR_H, col, side, feat)
    return panels

def main():
    rooms = MOVE['floors']
    doors_by = {fl: all_doors(fl) for fl in ('terreo','pav2')}
    panels = []
    for room in rooms:
        ds = doors_of(room, doors_by[room['floor']], rooms)
        panels.extend(walls_for(room, ds))
    data = dict(
        floors=MOVE['floors'],
        walls=panels,
        notes=dict(
            gap=GAP, thick=THICK, door_h=DOOR_H,
            feature='RECEPÇÃO / ESPERA, parede norte (de frente para quem entra pela porta oeste)',
        ),
        credits=[
            dict(item='Céu HDR', license='CC0', source='Poly Haven'),
            dict(item='WoodFloor051, Tiles107 (pisos)', license='CC0 1.0', source='https://ambientcg.com', author='ambientCG'),
        ],
    )
    (HERE/'paredes.json').write_text(json.dumps(data, ensure_ascii=False, indent=2))
    print(f"{len(rooms)} ambientes, {len(panels)} painéis de pintura")
    feat = [p for p in panels if p.get('feature')]
    print('destaque', len(feat), feat[0] if feat else None)

if __name__ == '__main__':
    main()
